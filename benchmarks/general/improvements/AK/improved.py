"""Offline reductions using additive offsets and overlapping idempotent blocks."""

from itertools import accumulate
from math import gcd, isqrt
from operator import mul

try:
    from math import sumprod
except ImportError:
    def sumprod(xs, ys):
        return sum(map(mul, xs, ys))


_FULL = (1 << 128) - 1


def _audio(rows, a, b):
    segment = rows[a:b]
    return max(map(abs, segment)), sumprod(segment, segment)


def _audio_join(x, y):
    return max(x[0], y[0]), x[1] + y[1]


def _jobs(rows, a, b):
    duration = finish = 0
    for length, release in rows[a:b]:
        duration += length
        if finish < release:
            finish = release
        finish += length
    return duration, finish


def _jobs_join(x, y):
    return x[0] + y[0], max(x[1] + y[0], y[1])


def _paint(rows, a, b):
    free, ink = _FULL, 0
    for i in range(b - 1, a - 1, -1):
        mask, bits = rows[i]
        take = free & mask
        ink |= bits & take
        free ^= take
        if not free:
            break
    return _FULL ^ free, ink


def _paint_join(x, y):
    return x[0] | y[0], (x[1] & ~y[0]) | y[1]


def _paint_tails(rows, spans, limit):
    # The final strokes alone suffice once they cover the strip.
    replies = []
    for a, b in spans:
        if a == b:
            replies.append(None)
            continue
        start = max(a, b - limit)
        answer = _paint(rows, start, b)
        if start > a and answer[0] != _FULL:
            return None
        replies.append(answer)
    return tuple(replies)


def _shared_jobs(rows, spans, lo, cut, hi):
    # Prepending extends the required finish to at least release + total.
    left = [(0, 0)]
    total = end = 0
    for length, release in reversed(rows[lo:cut]):
        total += length
        bound = total + release if release > 0 else total
        if end < bound:
            end = bound
        left.append((total, end))
    right = [(0, 0)]
    total = end = 0
    for length, release in rows[cut:hi]:
        total += length
        end = (release if end < release else end) + length
        right.append((total, end))

    replies = []
    for a, b in spans:
        if a == b:
            replies.append(None)
            continue
        t, f = left[cut - a]
        u, g = right[b - cut]
        f += u
        replies.append((t + u, g if g > f else f))
    return tuple(replies)


def _shared_paint(rows, spans, lo, cut, hi):
    # Store transparent pixels, so an ordered composition needs no bitwise NOT.
    left = [(_FULL, 0)]
    free, ink = _FULL, 0
    for i in range(cut - 1, lo - 1, -1):
        mask, bits = rows[i]
        take = free & mask
        free ^= take
        ink |= bits & take
        left.append((free, ink))
        if not free:
            left.extend([left[-1]] * (i - lo))
            break
    right = [(_FULL, 0)]
    free, ink = _FULL, 0
    for mask, bits in rows[cut:hi]:
        ink ^= (ink ^ bits) & mask
        free ^= free & mask
        right.append((free, ink))

    replies = []
    for a, b in spans:
        if a == b:
            replies.append(None)
            continue
        x, u = left[cut - a]
        y, v = right[b - cut]
        replies.append((_FULL ^ (x & y), (u & y) | v))
    return tuple(replies)


def _two_regions(rows, spans, lo, hi):
    # A maximum certifies its own region, even when both global leaders
    # are in the other region. Pay for at most one extra pass on misses.
    xs = rows[lo:hi]
    powers = list(map(mul, xs, xs))
    prefix = list(accumulate(powers, initial=0))
    mid = len(xs) // 2
    x = max(powers[:mid])
    y = max(powers[mid:])
    i = powers.index(x, 0, mid)
    j = powers.index(y, mid)
    first, second = isqrt(x), isqrt(y)
    budget = len(xs)
    replies = []
    for a, b in spans:
        if a == b:
            replies.append(None)
            continue
        a -= lo
        b -= lo
        if a <= i < b and (b <= mid or x >= y):
            peak = first
        elif a <= j < b and (a >= mid or y >= x):
            peak = second
        else:
            budget -= b - a
            if budget < 0:
                return None
            peak = isqrt(max(powers[a:b]))
        replies.append((peak, prefix[b] - prefix[a]))
    return tuple(replies)


def _levels(values, combine, limit):
    # Level p holds every start of a length 2**p window up to the limit.
    table = [values]
    step = 1
    while 2 * step <= limit:
        values = list(map(combine, values, values[step:]))
        table.append(values)
        step *= 2
    return table


def _cover(levels, combine, i, j):
    p = (j - i).bit_length() - 1
    level = levels[p]
    second = j - (1 << p)
    return level[i] if i == second else combine(level[i], level[second])


def _blocked(kind, rows, spans, lo, hi, size, scan, join):
    stop = hi - (hi - lo) % size
    tiles = [scan(rows, i, i + size) for i in range(lo, stop, size)]
    if kind == "paint":
        values, combine = tiles, _paint_join
    elif kind == "audio":
        peaks, energies = zip(*tiles)
        offsets = list(accumulate(energies, initial=0))
        values, combine = peaks, max
    else:
        durations, finishes = zip(*tiles)
        offsets = list(accumulate(durations, initial=0))
        # A block finishing at e contributes e plus all subsequent durations.
        values = [e - offsets[i + 1] for i, e in enumerate(finishes)]
        combine = max

    # Double at every start only up to a logarithmic stride. Higher levels
    # need aligned starts only, since wide queries can overlap their edges.
    bits = len(tiles).bit_length()
    stride = 1 << (bits.bit_length() - 1)
    longest = max(b - a for a, b in spans) // size
    # Don't build long windows for a queue consisting only of short spans.
    low = _levels(values, combine, min(stride, longest))
    windows = low[-1]
    if longest >= 2 * stride:
        high = _levels(windows[::stride], combine, longest // stride)
    replies = []
    for a, b in spans:
        if a == b:
            replies.append(None)
            continue
        i, j = (a - lo + size - 1) // size, (b - lo) // size
        if j <= i:
            replies.append(scan(rows, a, b))
            continue
        if j == i + 1:
            result = tiles[i]
        else:
            if j - i < 2 * stride:
                value = _cover(low, combine, i, j)
            else:
                first = (i + stride - 1) // stride
                last = j // stride
                value = _cover(high, combine, first, last)
                if i != first * stride:
                    value = combine(windows[i], value)
                if j != last * stride:
                    value = combine(value, windows[j - stride])
            if kind == "audio":
                result = value, offsets[j] - offsets[i]
            elif kind == "jobs":
                result = offsets[j] - offsets[i], value + offsets[j]
            else:
                result = value

        if lo + j * size < b:
            result = join(result, scan(rows, lo + j * size, b))
        if a < lo + i * size and (kind != "paint" or result[0] != _FULL):
            result = join(scan(rows, a, lo + i * size), result)
        replies.append(result)
    return tuple(replies)


def _short_grid(rows, spans, lo, hi, step):
    # A bounded number of peak comparisons avoids building doubling levels.
    tiles = [_audio(rows, i, i + step) for i in range(lo, hi, step)]
    peaks, energy = zip(*tiles)
    prefix = list(accumulate(energy, initial=0))
    replies = []
    for a, b in spans:
        if a == b:
            replies.append(None)
            continue
        i, j = (a - lo) // step, (b - lo) // step
        if i + 1 == j:
            replies.append(tiles[i])
        else:
            replies.append((max(peaks[i:j]), prefix[j] - prefix[i]))
    return tuple(replies)


def improved(payload):
    kind, rows, spans = payload
    if kind == "audio":
        scan, join = _audio, _audio_join
    elif kind == "jobs":
        scan, join = _jobs, _jobs_join
    elif kind == "paint":
        scan, join = _paint, _paint_join
    else:
        raise ValueError(kind)

    q = len(spans)
    if not q:
        return ()
    starts, stops = zip(*spans)
    lo, hi = min(starts), max(stops)
    width = hi - lo
    requested = sum(stops) - sum(starts)
    if requested <= width:
        return tuple(scan(rows, a, b) if a < b else None for a, b in spans)

    last, cut = max(starts), min(stops)
    if lo == last and cut == hi:
        return (scan(rows, lo, hi),) * q
    if kind == "paint" and all(a == b or rows[b - 1][0] == _FULL for a, b in spans):
        return tuple((_FULL, rows[b - 1][1] & _FULL) if a < b else None for a, b in spans)
    if last <= cut and width <= 16 * q:
        if kind == "jobs":
            return _shared_jobs(rows, spans, lo, cut, hi)
        if kind == "paint":
            return _shared_paint(rows, spans, lo, cut, hi)

    if kind == "paint":
        result = _paint_tails(rows, spans, 1 + width // q)
        if result is not None:
            return result

    grid = (gcd(*starts, *stops) if lo == 0 else
            gcd(*(x - lo for x in starts + stops)))
    if grid > 1 and width <= 4 * q * grid:
        if kind == "audio" and requested <= 4 * (width + q * grid):
            return _short_grid(rows, spans, lo, hi, grid)
        size = grid
    else:
        if kind == "audio" and 1 < width <= 16 * q:
            result = _two_regions(rows, spans, lo, hi)
            if result is not None:
                return result
        size = max(1, width // q)

    return _blocked(kind, rows, spans, lo, hi, size, scan, join)
