"""Bounded bidirectional period discovery and replay of ordered events."""

from bisect import bisect_right
from itertools import accumulate
from math import gcd


def _pending(data):
    """Check a previously unresolved gap with one much longer anchor."""
    n = len(data)
    if n > 2 * 1024:
        width = min(n // 2, 16384)
        p = data.find(memoryview(data)[:width], 1, 2 * width)
        if p > 0:
            # The overlap proves a period p up through width + p.
            word = data[:p]
            stop = p + (width // p) * p
            while data.startswith(word, stop):
                stop += p
            yield word, stop // p
            if stop < n:
                yield data[stop:], 1
            return
    yield data, 1


def _spans(data):
    """Emit (word, multiplicity) covering the stream in order."""
    n = len(data)
    start = probe = 0
    while probe + 128 <= n:
        # A long match is only a candidate until we have two whole copies.
        j = data.find(data[probe:probe + 64], probe + 1, probe + 64 + 1024)
        if j < 0:
            probe += 192
            continue
        p = j - probe
        word = data[probe:j]
        if p <= 64:
            stop = j + (64 // p) * p
        elif data.startswith(word, j):
            stop = j + p
        else:
            probe += 192
            continue

        # Compare in batches, then locate the first differing byte exactly
        # from the high end of a single bounded XOR.
        small = word * max(1, 256 // p)
        if n - stop >= 8 * len(small):
            large = small * 8
            while data.startswith(large, stop):
                stop += len(large)
        while data.startswith(small, stop):
            stop += len(small)
        size = min(len(small), n - stop)
        if size:
            diff = (int.from_bytes(data[stop:stop + size], 'big')
                    ^ int.from_bytes(small[:size], 'big'))
            stop += size - (diff.bit_length() + 7) // 8

        # Extend back into the pending literal. Equal low bytes prove that
        # the same period held before the probe, possibly in another phase.
        left = probe
        if probe > start:
            lo = max(start, probe - 192)
            diff = (int.from_bytes(data[lo:probe], 'big')
                    ^ int.from_bytes(data[lo + p:j], 'big'))
            back = ((diff & -diff).bit_length() - 1) // 8 if diff else probe - lo
            left = probe - back
        if left > start:
            yield from _pending(data[start:left])
        count = (stop - left) // p
        if left != probe:
            word = data[left:left + p]
        yield word, count
        start = left + count * p
        probe = stop + 32
    if start < n:
        yield from _pending(data[start:])


def _relay(state, data):
    level, active = state
    pair = b'-+' if active else b'+-'
    ticks = edges = 0
    for word, count in _spans(data):
        while count:
            old_level, old_active = level, active
            t, e = ticks, edges
            for sample in word:
                if sample:
                    if level < 5:
                        level += 1
                        if level == 5 and not active:
                            active = True
                            edges += 1
                elif level:
                    level -= 1
                    if not level and active:
                        active = False
                        edges += 1
                ticks += active
            count -= 1
            if count and level == old_level and active == old_active:
                ticks += (ticks - t) * count
                edges += (edges - e) * count
                break
    # Only one edge direction is possible in each on/off state.
    return (level, active), ticks, pair * (edges // 2) + pair[:edges % 2]


def _pack(used, data):
    fills = bytearray()
    mass = used
    for word, count in _spans(data):
        if count == 1:
            mass += sum(word)
            for x in word:
                new = used + x
                if new > 32:
                    fills.append(used)
                    used = x
                else:
                    used = new
            continue

        # A cut is a completed carton's right boundary in weight units.
        # Jump directly to the greatest item boundary fitting in each carton.
        prefix = list(accumulate(word, initial=0))
        step = prefix[-1]
        target = step * count
        mass += target
        cuts = [-used]
        seen = {} if used else {0: 0}
        base = len(fills)
        while cuts[-1] + 32 < target:
            q, r = divmod(cuts[-1] + 32, step)
            phase = bisect_right(prefix, r) - 1
            cut = q * step + prefix[phase]
            fills.append(cut - cuts[-1])
            cuts.append(cut)
            earlier = seen.get(phase)
            if earlier is None:
                seen[phase] = len(cuts) - 1
                continue

            # Repeating this phase repeats every subsequent cut distance.
            # Only cuts strictly before target close a carton.
            origin = cuts[earlier]
            copies, tail = divmod(target - 1 - cut, cut - origin)
            last = bisect_right(cuts, origin + tail, earlier) - 1
            if copies:
                fills.extend(fills[base + earlier:] * copies)
            if last > earlier:
                fills.extend(fills[base + earlier:base + last])
            used = tail + 1 - (cuts[last] - origin)
            break
        else:
            used = target - cuts[-1]
    return used, 32 * len(fills) + used - mass, bytes(fills)


def _toggles(prefix, width, n):
    # Each sum grows by < 256. Bit eight toggles exactly on an overflow.
    changed = prefix ^ (prefix >> (8 * width))
    high = changed.to_bytes(width * n, 'big')[width - 2::width]
    return high.translate(b'\x00\x01' * 128)


def _pixels(carry, data):
    """Return initial carry plus total brightness, and ordered dot bytes."""
    n = len(data)
    if n < 32:
        dots = bytearray()
        total = carry
        for x in data:
            total += x
            carry += x
            dots.append(carry >> 8)
            carry &= 255
        return total, bytes(dots)
    if n > 65535:
        total = carry
        pieces = []
        for pos in range(0, n, 65535):
            value, part = _pixels(total & 255, data[pos:pos + 65535])
            total += value - (total & 255)
            pieces.append(part)
        return total, b''.join(pieces)

    # One trailing zero digit gives X*B. The sum of all digits must be < B-1.
    width = 2 if n <= 255 else 3
    packed = bytearray(width * (n + 1))
    packed[width - 1:-width:width] = data
    packed[width - 2], packed[width - 1] = divmod(carry + data[0], 256)
    mask = (1 << (8 * width)) - 1
    prefix = int.from_bytes(packed, 'big') // mask
    return prefix & mask, _toggles(prefix, width, n)


def _raster(carry, data):
    parts = []
    dots = 0
    ones = None
    for word, count in _spans(data):
        if count == 1:
            value, out = _pixels(carry, word)
            parts.append(out)
        else:
            step = sum(word)
            span = min(count, 256 // gcd(step, 256))
            value = carry + count * step
            if len(word) == 1 and span >= 32:
                # Shared coefficient vectors [1,...,1] and [1,2,...,256].
                if ones is None:
                    ones = ((1 << 4096) - 1) // 65535
                    ramp = ones + ones // 65535
                prefix = (carry * ones + step * ramp) >> (16 * (256 - span))
                out = _toggles(prefix, 2, span)
            else:
                _, out = _pixels(carry, word * span)
            copies, tail = divmod(count, span)
            parts.append(out * copies)
            if tail:
                parts.append(out[:tail * len(word)])
        dots += value >> 8
        carry = value & 255
    return carry, dots, b''.join(parts)


def improved(payload):
    kind, state, data = payload
    if kind == 'relay':
        return _relay(state, data)
    if kind == 'pack':
        return _pack(state, data)
    if kind == 'raster':
        return _raster(state, data)
    raise ValueError(kind)
