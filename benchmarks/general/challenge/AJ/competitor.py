"""Certify periodic prefixes and use the state algebra of each byte stream."""

from math import gcd


def _frames(word, copies, used):
    sealed = bytearray()
    append = sealed.append
    if copies == 1:
        for size in word:
            used += size
            if used > 255:
                append(used - size)
                used = size
        return used, 255 * len(sealed) - sum(sealed), bytes(sealed)

    # Resolve a cycle by indexing previously observed word boundaries. The
    # final partial cycle is already in the trace, including its outgoing state.
    mass = used + copies * sum(word)
    seen = {}
    trace = []
    for i in range(copies):
        j = seen.get(used)
        if j is not None:
            loops, rest = divmod(copies - i, i - j)
            start = trace[j][1]
            used, stop = trace[j + rest]
            emitted = bytes(sealed)
            out = emitted + emitted[start:] * loops + emitted[start:stop]
            return used, 255 * len(out) - mass + used, out
        seen[used] = i
        trace.append((used, len(sealed)))
        for size in word:
            used += size
            if used > 255:
                append(used - size)
                used = size
    return used, 255 * len(sealed) - mass + used, bytes(sealed)


def _export(word, copies, quoted):
    # Odd quote parity alternates two complementary substitution masks.
    parts = word.split(b'"')
    flips = (len(parts) - 1) & 1
    parts[quoted::2] = [s.replace(b',', b'\t') for s in parts[quoted::2]]
    first = b'"'.join(parts)
    commas = word.count(b',')
    changed = commas - first.count(b',')
    if not flips or copies == 1:
        return quoted ^ flips, changed * copies, first * copies

    parts = word.split(b'"')
    other = 1 - quoted
    parts[other::2] = [s.replace(b',', b'\t') for s in parts[other::2]]
    pair = first + b'"'.join(parts)
    pairs, extra = divmod(copies, 2)
    return quoted ^ extra, pairs * commas + extra * changed, pair * pairs + first * extra


def _pixels(data, residual):
    out = bytearray()
    append = out.append
    for x in data:
        residual += x
        if residual >= 255:
            residual -= 255
            append(255)
        else:
            append(0)
    return residual, out.count(255), bytes(out)


def _screen(word, copies, residual):
    if copies == 1:
        return _pixels(word, residual)
    step = sum(word)
    period = 255 // gcd(step, 255)
    if period >= copies:
        return _pixels(word * copies, residual)

    # The phase advances by step modulo 255. One cycle fixes the full output.
    pattern = _pixels(word * period, residual)[2]
    whole, tail = divmod(copies, period)
    white, after = divmod(residual + step * copies, 255)
    return after, white, pattern * whole + pattern[:tail * len(word)]


def _bands(data, residual):
    # For constant tone t, pre-pixel states are e + i*t modulo 255.
    ramp = bytes(range(255)) * 255
    threshold = bytes(255) + b'\xff' * 256
    out = bytearray()
    tile = 16 * 1024
    for start in range(0, len(data), tile):
        block = data[start:start + tile]
        while block:
            if not block.startswith(block[:1] * 16):
                residual, _, part = _pixels(block, residual)
                out.extend(part)
                break
            rest = block.lstrip(block[:1])
            n = len(block) - len(rest)
            tone = block[0]
            if tone == 0 or tone == 255:
                out.extend(block[:n])
            else:
                stop = residual + min(255, n) * tone
                cycle = ramp[residual:stop:tone].translate(threshold[tone:tone + 256])
                if n > 255:
                    copies, extra = divmod(n, 255)
                    cycle = cycle * copies + cycle[:extra]
                out.extend(cycle)
                residual = (residual + n * tone) % 255
            block = rest
    return residual, out.count(255), bytes(out)


def competitor(payload):
    tag, state, data = payload
    if tag == 'screen':
        if len(data) >= 128 and data.startswith(data[:1] * 16):
            return _bands(data, state)
        run = _screen
    elif tag == 'frames':
        run = _frames
    elif tag == 'export':
        run = _export
    else:
        raise ValueError(tag)

    # The first repeated anchor proposes a word. Its last occurrence suggests
    # an endpoint. Only an exact comparison authorizes any repetition.
    pieces = []
    total = 0
    while len(data) >= 64:
        width = data.find(data[:32], 1, 288)
        if width < 0:
            break
        word = data[:width]
        copies = data.rfind(word) // width + 1
        length = copies * width
        # Each success removes at least one eighth of what remains. Even
        # misleading last occurrences cannot cause quadratic tail scans.
        if copies < 2 or length * 8 < len(data) or not data.startswith(word * copies):
            break
        result = run(word, copies, state)
        if not pieces and length == len(data):
            return result
        state, delta, part = result
        total += delta
        pieces.append(part)
        data = data[length:]

    if not pieces:
        return run(data, 1, state)
    if data:
        state, delta, part = run(data, 1, state)
        total += delta
        pieces.append(part)
    return state, total, b''.join(pieces)
