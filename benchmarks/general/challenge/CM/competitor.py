"""Run factoring with exact per-application summaries and packed raster sums."""

from math import gcd


def _runs(data):
    """Yield pairs (word, count) whose exact concatenation is data."""
    n = len(data)
    start = probe = 0
    while probe + 96 <= n:
        # An overlapping match proves periodicity for the first 64+p bytes.
        j = data.find(data[probe:probe+64], probe+1, probe+96)
        if j < 0:
            probe += 192
            continue
        word = data[probe:j]
        p = j - probe
        end = probe + (1 + 64 // p) * p

        # Verify more whole words. No assumptions about where noise starts.
        batch = max(64, 1024 // p)
        tile = word * batch
        while data.startswith(tile, end):
            end += len(tile)
        left = min(batch - 1, (n - end) // p)
        while left:
            test = (left + 1) // 2
            if data.startswith(word * test, end):
                end += p * test
                left -= test
            else:
                left = test - 1
        if probe > start:
            yield data[start:probe], 1
        yield word, (end - probe) // p
        start = end
        probe = end + 16
    if start < n:
        yield data[start:], 1


def _relay(state, data):
    level, on = state
    ticks = 0
    log = bytearray()
    for word, count in _runs(data):
        while count:
            old_level, old_on = level, on
            mark, before = len(log), ticks
            for x in word:
                if x:
                    if level < 5:
                        level += 1
                        if level == 5 and not on:
                            log.append(43)
                            on = True
                elif level > 0:
                    level -= 1
                    if level == 0 and on:
                        log.append(45)
                        on = False
                ticks += on
            count -= 1
            if count and level == old_level and on == old_on:
                ticks += count * (ticks - before)
                if len(log) > mark:
                    log.extend(log[mark:] * count)
                break
    return (level, on), ticks, bytes(log)


def _pack(used, data):
    closed = bytearray()
    weight = used
    for word, count in _runs(data):
        weight += sum(word) * count
        seen = [None] * 33 if count > 1 else None
        while count:
            if seen is not None:
                prev = seen[used]
                if prev is None:
                    seen[used] = count, len(closed)
                else:
                    old_count, mark = prev
                    copies, count = divmod(count, old_count - count)
                    if copies:
                        closed.extend(closed[mark:] * copies)
                    if not count:
                        break
                    seen = None
            for x in word:
                new = used + x
                if new <= 32:
                    used = new
                else:
                    closed.append(used)
                    used = x
            count -= 1
    waste = 32 * len(closed) + used - weight
    return used, waste, bytes(closed)


def _dots(carry, pixels):
    """Return the exact sequence of overflow events for a single byte span."""
    n = len(pixels)
    if n < 32:
        out = bytearray()
        for shade in pixels:
            carry += shade
            out.append(carry >> 8)
            carry &= 255
        return bytes(out)

    pieces = []
    for i in range(0, n, 65535):
        chunk = pixels[i:i+65535]
        size = len(chunk)
        # One base-2**24 digit per shade. Every prefix sum fits in a digit.
        padded = bytearray(3 * size)
        padded[2::3] = chunk
        word = int.from_bytes(padded, 'big') + (carry << (24 * (size - 1)))
        prefix = word + word // 16777215
        carry = prefix & 255
        levels = (prefix >> 8) & int.from_bytes(b'\x00\xff\xff' * size, 'big')
        deltas = levels - (levels >> 24)
        pieces.append(deltas.to_bytes(3 * size, 'big')[2::3])
    return b''.join(pieces)


def _raster(carry, data):
    parts = []
    total = 0
    for word, count in _runs(data):
        brightness = sum(word)
        if count == 1:
            parts.append(_dots(carry, word))
        else:
            period = 256 // gcd(brightness, 256)
            span = min(period, count)
            dots = _dots(carry, word * span)
            copies, tail = divmod(count, span)
            parts.append(dots * copies)
            if tail:
                parts.append(dots[:tail * len(word)])
        value = carry + count * brightness
        total += value >> 8
        carry = value & 255
    return carry, total, b''.join(parts)


def competitor(payload):
    kind, state, data = payload
    if kind == 'relay':
        return _relay(state, data)
    if kind == 'pack':
        return _pack(state, data)
    if kind == 'raster':
        return _raster(state, data)
    raise ValueError(kind)
