"""Evaluate periodic byte streams using cumulative input and output thresholds."""

from bisect import bisect_left, bisect_right
from itertools import accumulate
from math import gcd


def _frames(word, copies, used):
    if copies == 1:
        out = bytearray()
        append = out.append
        for size in word:
            fill = used + size
            if fill > 255:
                append(used)
                used = size
            else:
                used = fill
        return used, 255 * len(out) - sum(out), bytes(out)

    # A threshold is the cumulative message mass that would fill a frame.
    # The last prefix at or below it locates the next actual cut.
    prefix = tuple(accumulate(word, initial=0))
    mass = prefix[-1]
    total = copies * mass
    limit = 255 - used
    if total <= limit:
        return used + total, 0, b""
    seen = {}
    limits = []
    sealed = bytearray()
    while limit < total:
        phase = limit % mass
        j = seen.get(phase)
        if j is not None:
            start = limits[j]
            cycles, tail = divmod(total - limit, limit - start)
            limits.append(limit)
            stop = bisect_left(limits, start + tail, j)
            after = 255 + start + tail - limits[stop]
            trace = bytes(sealed)
            out = trace + trace[j:] * cycles + trace[j:stop]
            return after, 255 * len(out) - total + after - used, out
        seen[phase] = len(sealed)
        limits.append(limit)
        fill = 255 - phase + prefix[bisect_right(prefix, phase) - 1]
        sealed.append(fill)
        limit += fill
    after = 255 + total - limit
    return after, 255 * len(sealed) - total + after - used, bytes(sealed)


def _export(word, copies, quoted):
    commas = word.count(b",")
    if not commas:
        return quoted ^ (word.count(b'"') & copies & 1), 0, word * copies
    if b'"' not in word:
        if quoted:
            return quoted, 0, word * copies
        return quoted, commas * copies, word.replace(b",", b"\t") * copies

    parts = word.split(b'"')
    dual = len(parts) % 2 == 0 and copies > 1
    other = parts.copy() if dual else None
    for i in range(quoted, len(parts), 2):
        parts[i] = parts[i].replace(b",", b"\t")
    first = b'"'.join(parts)
    changed = commas - first.count(b",")
    if not dual:
        return quoted ^ ((len(parts) - 1) & 1), changed * copies, first * copies
    for i in range(1 - quoted, len(parts), 2):
        other[i] = other[i].replace(b",", b"\t")
    pairs, extra = divmod(copies, 2)
    out = (first + b'"'.join(other)) * pairs + first * extra
    return quoted ^ extra, commas * pairs + changed * extra, out


def _pixels(data, residual):
    out = bytearray()
    append = out.append
    for tone in data:
        residual += tone
        if residual >= 255:
            residual -= 255
            append(255)
        else:
            append(0)
    return residual, out.count(255), bytes(out)


def _screen(word, copies, residual):
    if copies == 1:
        return _pixels(word, residual)
    mass = sum(word)
    step = mass % 255
    white, after = divmod(residual + copies * mass, 255)
    if not step:
        return after, white, _pixels(word, residual)[2] * copies

    # Column i of the repeated word sees an arithmetic progression of
    # residuals. A single threshold table converts that whole column.
    period = 255 // gcd(step, 255)
    rows = min(copies, period)
    if rows <= 16:
        tile = _pixels(word * rows, residual)[2]
    else:
        width = len(word)
        span = rows * step
        ramp = bytes.maketrans(b"", b"")[:255] * (span // 255 + 2)
        table = bytes(255) + b"\xff" * 256
        matrix = bytearray(rows * width)
        for i, tone in enumerate(word):
            column = ramp[residual:residual + span:step]
            matrix[i::width] = column.translate(table[tone:tone + 256])
            residual = (residual + tone) % 255
        tile = bytes(matrix)
    if copies == rows:
        return after, white, tile
    repeats, tail = divmod(copies, rows)
    return after, white, tile * repeats + tile[:tail * len(word)]


def _bands(block, residual, ramp, table, pieces):
    """Consume consecutive flat bands in a bounded window."""
    white = 0
    while block:
        rest = block.lstrip(block[:1])
        n = len(block) - len(rest)
        if n < 16 and rest:
            break
        tone = block[0]
        if tone == 0 or tone == 255:
            pieces.append(block[:n])
            if tone:
                white += n
        else:
            stop = residual + min(n, 255) * tone
            part = ramp[residual:stop:tone].translate(table[tone:tone + 256])
            if n > 255:
                copies, tail = divmod(n, 255)
                part = part * copies + part[:tail]
            pieces.append(part)
            count, residual = divmod(residual + n * tone, 255)
            white += count
        block = rest
    return residual, white, len(block)


def _extend(data, view, pos, width):
    """Find a verified run even if the same word reappears after a gap."""
    available = (len(data) - pos) // width
    done = 1 + (63 + width) // width
    end = pos + done * width
    if done > available or not data.startswith(view[pos:end - width], pos + width):
        return pos
    while done < available:
        step = min(done, available - done)
        if data.startswith(view[pos:pos + step * width], pos + done * width):
            done += step
            continue
        high = done + step
        while high - done > 1:
            mid = (high + done) // 2
            if data.startswith(view[pos:pos + (mid - done) * width], pos + done * width):
                done = mid
            else:
                high = mid
        break
    return pos + done * width


def improved(payload):
    tag, state, data = payload
    if tag == "frames":
        run = _frames
    elif tag == "export":
        if b"," not in data:
            return state ^ (data.count(b'"') & 1), 0, data
        if b'"' not in data:
            if state:
                return state, 0, data
            return state, data.count(b","), data.replace(b",", b"\t")
        run = _export
    elif tag == "screen":
        run = _screen
    else:
        raise ValueError(tag)

    n = len(data)
    if n < 64:
        return run(data, 1, state)
    view = memoryview(data)
    pieces = []
    pos = literal = total = 0
    # Charge each backward proposal against a linear scan allowance.
    credit = 3 * n
    ramp = None
    # A whole-job tile can be long. Keep the frame prefix index bounded.
    first_limit = 1048 if run is _frames else n // 2 + 24
    while n - pos >= 64:
        if run is _screen and data.startswith(data[pos:pos + 1] * 16, pos):
            if literal < pos:
                state, delta, part = run(data[literal:pos], 1, state)
                pieces.append(part)
                total += delta
            if ramp is None:
                ramp = bytes.maketrans(b"", b"")[:255] * 255
                table = bytes(255) + b"\xff" * 256
            end = min(n, pos + 4096)
            state, delta, left = _bands(data[pos:end], state, ramp, table, pieces)
            total += delta
            literal = pos = end - left
            continue

        limit = pos + 1048 if pos else first_limit
        following = data.find(data[pos:pos + 24], pos + 1, limit)
        if following < 0:
            pos += 193
            continue
        width = following - pos
        word = data[pos:following]
        end = pos
        if n - pos <= credit:
            credit -= n - pos
            last = min(data.rfind(word[:24], following), n - width)
            if last >= following:
                guess = following + (last - pos) // width * width
                if data.startswith(view[pos:guess - width], following):
                    end = guess
        if end == pos:
            end = _extend(data, view, pos, width)
            if end == pos and n - pos >= 192:
                # A short repeated field can obscure a longer record.
                retry = data.find(data[pos:pos + 96], following + 1, pos + 1120)
                if retry >= 0:
                    width = retry - pos
                    word = data[pos:retry]
                    end = _extend(data, view, pos, width)
            if end == pos:
                pos += 193
                continue
        if literal < pos:
            state, delta, part = run(data[literal:pos], 1, state)
            total += delta
            pieces.append(part)
        result = run(word, (end - pos) // width, state)
        if not pieces and end == n:
            return result
        state, delta, part = result
        total += delta
        pieces.append(part)
        literal = pos = end

    if not pieces:
        return run(data, 1, state)
    if literal < n:
        state, delta, part = run(data[literal:], 1, state)
        total += delta
        pieces.append(part)
    return state, total, b"".join(pieces)
