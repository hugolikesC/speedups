"""Sparse exact states via inverse thresholds, interval clamps and packed sums."""

from itertools import chain
from operator import lshift


_SHIFTS = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)


def _samples(x, pixels, points):
    values = {}
    start = 0
    for end in points:
        if end == start + 1:
            x = (x + pixels[start]) >> 1
        elif end - start < 12:
            for pixel in pixels[start:end]:
                x = (x + pixel) >> 1
        else:
            # The suffix acts as (input + s) >> 12. At most one carry
            # is unknown. Pull its threshold back only while undecided.
            j = end - 12
            s = sum(map(lshift, pixels[j:end], _SHIFTS))
            need = 4096 - (s & 4095)
            while 0 < need <= 255 and j > start:
                j -= 1
                need = 2 * need - pixels[j]
            x = (s >> 12) + (x >= need)
        values[end] = x
        start = end
    return values


def _ranges(x, height, rows, points):
    values = {}
    start = 0
    span = height - 1
    for end in points:
        if end > start:
            # While focus intervals intersect, their composition is the
            # clamp to the intersection. A disjoint older interval picks
            # the nearer endpoint of the already processed suffix.
            small = large = rows[end - 1]
            for j in range(end - 2, start - 1, -1):
                row = rows[j]
                if row < small:
                    if row <= large - span:
                        x = large - span
                        break
                    small = row
                elif row > large:
                    if row >= small + span:
                        x = small
                        break
                    large = row
            else:
                if x > small:
                    x = small
                elif x < large - span:
                    x = large - span
        values[end] = (x, x + height)
        start = end
    return values


def _unclipped(x, capacity, supply, sales):
    """Recover all levels strictly before the first detected violation."""
    n = len(supply)
    # Starting in [0, capacity], each next unbounded value is <=255
    # and any negative value wraps strictly above capacity.
    allowed = bytes(range(256 - capacity))
    if supply.translate(None, allowed) or sales.translate(None, allowed):
        return b""
    sold = int.from_bytes(sales, "little")
    delta = x + int.from_bytes(supply, "little") - sold
    bits = 8 * n
    mask = (1 << bits) - 1
    # Multiplication by 1 + 256 + ... + 256**(n-1) gives prefix sums.
    packed = (((delta << bits) - delta) // 255) & mask
    levels = packed.to_bytes(n, "little")
    invalid = bytes(capacity + 1) + b"\x01" * (255 - capacity)
    below = levels.translate(invalid).find(1)
    limit = below if below >= 0 else n
    filled = ((packed + sold) & mask).to_bytes(n, "little")
    above = filled.translate(invalid).find(1, 0, limit)
    return levels[:above if above >= 0 else limit]


def _inventory(x, capacity, streams, points):
    supply, sales = streams
    start = 0
    values = {0: x}
    can_pack = capacity < 256
    for end in points:
        if end <= start:
            continue
        # The suffix maps y to clamp(y + delta, low, capacity + high).
        delta = low = high = 0
        cut = max(start, end - 32)
        for j in range(end - 1, cut - 1, -1):
            delta -= sales[j]
            if delta < high:
                high = delta
                if low - high >= capacity:
                    x = low
                    break
            delta += supply[j]
            if delta > low:
                low = delta
                if low - high >= capacity:
                    x = capacity + high
                    break
        else:
            if cut > start:
                # Pay for at most one bulk calculation per job, only
                # after an unresolved suffix. Keep its certified prefix.
                if can_pack and points[-1] - start >= 512:
                    can_pack = False
                    last = points[-1]
                    levels = _unclipped(x, capacity, supply[start:last], sales[start:last])
                    stop = start + len(levels)
                    if stop >= end:
                        for t in points:
                            if start < t <= stop:
                                values[t] = levels[t - start - 1]
                        x, start = levels[-1], stop
                        continue
                    if levels:
                        resume = min(stop, cut)
                        x, start = levels[resume - start - 1], resume
                for add, take in zip(supply[start:cut], sales[start:cut]):
                    x += add
                    if x > capacity:
                        x = capacity
                    x -= take
                    if x < 0:
                        x = 0
            x += delta
            if x < low:
                x = low
            elif x > capacity + high:
                x = capacity + high
        values[end] = x
        start = end
    return values


def competitor(payload):
    kind, initial, size, data, requests = payload
    points = sorted(set(chain.from_iterable(requests)))
    if kind == "smooth":
        lookup = _samples(initial, data, points).__getitem__
        return tuple(bytes(map(lookup, group)) for group in requests)
    if kind == "viewport":
        values = _ranges(initial, size, data, points)
    else:
        values = _inventory(initial, size, data, points)
    lookup = values.__getitem__
    return tuple(tuple(map(lookup, group)) for group in requests)
