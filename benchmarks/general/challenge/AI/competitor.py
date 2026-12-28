"""Exact restart points for local revisions of an immutable byte stream."""

from itertools import accumulate


def _report(data, queue, trace=None):
    state = total = 0
    if queue:
        for b in data:
            state -= b >> 4
            if state < 0:
                state = 0
            total += state
            state += 1 + (b & 15)
            if trace is not None:
                trace.append((state, total))
    else:
        for width in data:
            if width and state and state + width < 72:
                state += width + 1
            else:
                if not width or state:
                    total += 1
                state = width
            if trace is not None:
                trace.append((state, total))
    return total, state


def _replay(data, diff, queue, trace):
    n = len(data)
    final, result = trace[n]
    while diff:
        # Highest differing bit identifies the leftmost unrepaired byte.
        i = n - ((diff.bit_length() + 7) >> 3)
        state, previous = trace[i]
        result += previous
        while True:
            b = data[i]
            if queue:
                state -= b >> 4
                if state < 0:
                    state = 0
                result += state
                state += 1 + (b & 15)
            elif b and state and state + b < 72:
                state += b + 1
            else:
                if not b or state:
                    result += 1
                state = b
            i += 1
            if i == n:
                return result - trace[n][1], state
            if state == trace[i][0]:
                break
        # Replace the reference contribution only through this meeting point.
        result -= trace[i][1]
        diff &= (1 << ((n - i) << 3)) - 1
    return result, final


def _encode(data, trace=None):
    result = bytearray()
    color = count = 0
    for x in data:
        if color != x or count == 255:
            if count:
                result.append(count)
                result.append(color)
            color, count = x, 1
        else:
            count += 1
        if trace is not None:
            trace.append((len(result), count))
    if count:
        result.append(count)
        result.append(color)
    return bytes(result)


def _splice(data, diff, base, trace, encoded):
    n = len(data)
    cut = 0
    result = bytearray()
    while diff:
        i = n - ((diff.bit_length() + 7) >> 3)
        end, count = trace[i]
        color = base[i - 1] if i else 0
        result += encoded[cut:end]
        while True:
            x = data[i]
            if x != color or count == 255:
                if count:
                    result.append(count)
                    result.append(color)
                count = 1
                color = x
            else:
                count += 1
            i += 1
            if i == n:
                result.append(count)
                result.append(color)
                return bytes(result)
            if count == trace[i][1] and color == base[i - 1]:
                break
        # Exclude the pending run. Its eventual flush belongs to the suffix.
        cut = trace[i][0]
        diff &= (1 << ((n - i) << 3)) - 1
    result += encoded[cut:]
    return bytes(result)


def _independent(data, queue, pack, tables):
    if pack:
        return _encode(data)
    n = len(data)
    if queue and n >= 64:
        services = data.translate(tables[0])
        if min(services) >= max(data) >> 4:
            # Every gap after the first is covered by the preceding service.
            # Encoded increments are service - gap + 15, with gap[0] undone.
            increments = data.translate(tables[1])
            gap = data[0] >> 4
            waits = sum(accumulate(increments)) + n*gap - 15*n*(n+1)//2 - sum(services)
            return waits, sum(increments) + gap - 15*n
    return _report(data, queue)


def competitor(payload):
    tag, streams = payload
    if not streams:
        return ()
    queue, pack = tag == "queue", tag == "pack"
    base = streams[0]
    n = len(base)
    answers = dict.fromkeys(streams)
    anchor = int.from_bytes(base, "big") if 32 <= n <= 8192 and len(answers) > 1 else None
    trace = tables = None
    for data in answers:
        if data is base:
            continue
        if anchor is not None and len(data) == n:
            diff = anchor ^ int.from_bytes(data, "big")
            if diff.bit_count() <= min(n // 3, 128):
                if trace is None:
                    trace = [(0, 0)]
                    answers[base] = _encode(base, trace) if pack else _report(base, queue, trace)
                if pack:
                    answers[data] = _splice(data, diff, base, trace, answers[base])
                else:
                    answers[data] = _replay(data, diff, queue, trace)
                continue
        if queue and tables is None and len(data) >= 64:
            scale = bytes(range(32))
            tables = (bytes(range(1, 17)) * 16,
                      b"".join(scale[i:i+16] for i in range(16, 0, -1)))
        answers[data] = _independent(data, queue, pack, tables)
    if trace is None:
        if tables is None:
            answers[base] = _encode(base) if pack else _report(base, queue)
        else:
            answers[base] = _independent(base, queue, pack, tables)
    return tuple(answers[data] for data in streams)
