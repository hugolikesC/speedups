"""Online integer-parameter queries with a small ordered interval directory."""

from bisect import bisect_left, bisect_right, insort
from itertools import accumulate, repeat


_STOP = 1 << 256  # exclusive upper bound on legal parameters


def _lines(sums, width):
    # Find each end and tighten the validity interval in the same pass.
    ends = []
    floor, stop = 0, _STOP
    last = len(sums) - 1
    start = 0
    while start < last:
        offset = sums[start]
        first = start + 1
        end = bisect_right(sums, offset + width, first) - 1
        if end < first:
            end = first
        elif end > first:
            size = sums[end] - offset
            if size > floor:
                floor = size
        ends.append(end)
        if end != last:
            over = sums[end + 1] - offset
            if over < stop:
                stop = over
        start = end
    return floor, stop, tuple(ends)


def _journey(edges, limit):
    target = len(edges) - 1
    if not target:
        return 0, _STOP, (0,)

    # Keep the fee of the exact edge that first reached a vertex. A
    # different parallel edge need not have the same priority.
    parent = [-1] * len(edges)
    paid = [0] * len(edges)
    parent[0] = 0
    frontier = [0]
    stop = _STOP
    for src in frontier:
        for dst, fee in edges[src]:
            if parent[dst] != -1:
                continue
            if fee > limit:
                if fee < stop:
                    stop = fee
                continue
            if dst == target:
                path = [dst, src]
                floor = fee
                while src:
                    if paid[src] > floor:
                        floor = paid[src]
                    src = parent[src]
                    path.append(src)
                path.reverse()
                return floor, stop, tuple(path)
            parent[dst] = src
            paid[dst] = fee
            frontier.append(dst)
    return 0, stop, ()


def _events(samples, tolerance):
    if not samples:
        return 0, _STOP, ()
    # A reading inside the inner window cannot set a new skipped-distance
    # record. Compute distances only outside it, recentering after a jump.
    center = left = right = samples[0]
    picked = [0]
    floor, stop = 0, _STOP
    for i, sample in enumerate(samples):
        if sample < left or sample > right:
            gap = abs(sample - center)
            if gap <= tolerance:
                floor = gap
            else:
                picked.append(i)
                center = sample
                if gap < stop:
                    stop = gap
            left, right = center - floor, center + floor
    return floor, stop, tuple(picked)


def competitor(payload):
    kind, data, queries = payload
    if kind == "asof":
        return tuple(map(bisect_right, repeat(data), queries))
    if kind == "wrap":
        data = tuple(accumulate(data, initial=0))
        evaluate = _lines
    elif kind == "route":
        evaluate = _journey
    elif kind == "sensor":
        evaluate = _events
    else:
        raise ValueError(kind)

    # Fast path for the current interval. The directory also finds older
    # answers after reversals, without knowing future parameter values.
    bands = [(-1, 0, ())]
    floor, stop, answer = bands[0]
    out = []
    for x in queries:
        if x < floor or x >= stop:
            before = bisect_left(bands, (x + 1,)) - 1
            floor, stop, answer = bands[before]
            if x >= stop:
                band = evaluate(data, x)
                floor, stop, answer = band
                if len(bands) == 17:
                    del bands[1:]
                insort(bands, band)
        out.append(answer)
    return tuple(out)
