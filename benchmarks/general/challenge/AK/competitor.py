"""Batch interval summaries using exact witnesses and dense boundary tables."""

from itertools import accumulate
from math import gcd, isqrt
from operator import mul

try:
    from math import sumprod
except ImportError:
    def sumprod(xs, ys):
        return sum(map(mul, xs, ys))


def _sample_range(xs):
    return max(map(abs, xs)), sumprod(xs, xs)


def _audio(samples, spans, starts, stops):
    # Discover a common grid instead of choosing a fixed block length.
    origin = min(starts)
    step = gcd(*(x - origin for x in starts + stops)) if origin else gcd(*starts, *stops)
    if step > 1 and (max(stops) - origin) // step <= 2 * len(spans):
        peaks, energies = [], []
        for i in range(origin, max(stops), step):
            block = samples[i:i + step]
            peaks.append(max(map(abs, block)))
            energies.append(sumprod(block, block))
        out = []
        for a, b in spans:
            if a == b:
                out.append(None)
                continue
            i, j = (a - origin) // step, (b - origin) // step
            if j == i + 1:
                out.append((peaks[i], energies[i]))
            else:
                out.append((max(peaks[i:j]), sum(energies[i:j])))
        return tuple(out)

    # Two global maxima certify any interval containing one of their positions.
    powers = list(map(mul, samples, samples))
    sums = list(accumulate(powers, initial=0))
    first = max(powers)
    p = powers.index(first)
    powers[p] = -1
    second = max(powers)
    q = powers.index(second)
    powers[p] = first
    x, y = isqrt(first), isqrt(second)
    out = []
    for a, b in spans:
        if a == b:
            out.append(None)
            continue
        if a <= p < b:
            peak = x
        elif a <= q < b:
            peak = y
        else:
            peak = isqrt(max(powers[a:b]))
        out.append((peak, sums[b] - sums[a]))
    return tuple(out)


def _schedule(rows, a, b):
    duration = finish = 0
    for length, release in rows[a:b]:
        duration += length
        finish = (release if release > finish else finish) + length
    return duration, finish


def _jobs(rows, spans, starts, stops):
    # Each release plus the remaining work is a candidate finishing time.
    # Store the earliest index attaining each suffix maximum.
    n = max(stops)
    work = [0] * (n + 1)
    deadline = [0] * n
    index = [0] * n
    total = latest = 0
    witness = n
    for i in range(n - 1, min(starts) - 1, -1):
        length, release = rows[i]
        total += length
        candidate = total + release if release > 0 else total
        if candidate >= latest:
            latest, witness = candidate, i
        work[i], deadline[i], index[i] = total, candidate, witness

    out = []
    for a, b in spans:
        if a == b:
            out.append(None)
        else:
            k = index[a]
            finish = deadline[k] if k < b else max(deadline[a:b])
            out.append((work[a] - work[b], finish - work[b]))
    return tuple(out)


_FULL = (1 << 128) - 1


def _stroke_range(rows, a, b):
    untouched, pixels = _FULL, 0
    for i in range(b - 1, a - 1, -1):
        mask, bits = rows[i]
        touched = untouched & mask
        pixels |= touched & bits
        untouched ^= touched
        if not untouched:
            break
    return _FULL ^ untouched, pixels


def _paint(rows, spans, starts, stops):
    # Tabulate each boundary once around a common cut if one exists.
    lo, hi = min(starts), max(stops)
    pivot = min(stops)
    if pivot < max(starts):
        pivot = (lo + hi) // 2
    table = [None] * (hi + 1)
    table[pivot] = (0, 0)
    covered = pixels = 0
    for i in range(pivot - 1, lo - 1, -1):
        mask, bits = rows[i]
        pixels |= bits & (mask & ~covered)
        covered |= mask
        table[i] = (covered, pixels)
        if covered == _FULL:
            table[lo:i] = [table[i]] * (i - lo)
            break
    covered = pixels = 0
    for i in range(pivot, hi):
        mask, bits = rows[i]
        pixels ^= (pixels ^ bits) & mask
        covered |= mask
        table[i + 1] = (covered, pixels)

    out = []
    for a, b in spans:
        if a == b:
            out.append(None)
        elif a <= pivot <= b:
            mask, value = table[a]
            over, ink = table[b]
            out.append((mask | over, (value & ~over) | ink))
        else:
            out.append(_stroke_range(rows, a, b))
    return tuple(out)


def competitor(payload):
    kind, rows, spans = payload
    if not spans:
        return ()
    starts, stops = zip(*spans)
    sparse = sum(stops) - sum(starts) <= len(rows)
    if kind == "audio":
        if sparse or len(rows) < 2:
            return tuple(_sample_range(rows[a:b]) if a < b else None for a, b in spans)
        return _audio(rows, spans, starts, stops)
    if kind == "jobs":
        if sparse:
            return tuple(_schedule(rows, a, b) if a < b else None for a, b in spans)
        return _jobs(rows, spans, starts, stops)
    if kind == "paint":
        if sparse:
            return tuple(_stroke_range(rows, a, b) if a < b else None for a, b in spans)
        return _paint(rows, spans, starts, stops)
    raise ValueError(kind)
