"""Exact signed load durations from a bounded local grid or a sorted sweep."""

from collections import Counter
from itertools import accumulate, islice
from operator import itemgetter


_BLOCK = 4096


def _finish(counts, partial, idle):
    if idle:
        counts[0] = counts.get(0, 0) + idle
    if not partial:
        return tuple(sorted(counts.items()))

    # A load can reappear after a table flush. Combine equal sorted keys.
    partial.extend(counts.items())
    partial.sort(key=itemgetter(0))
    rows = iter(partial)
    previous, duration = next(rows)
    result = []
    for level, ticks in rows:
        if level == previous:
            duration += ticks
        else:
            result.append((previous, duration))
            previous, duration = level, ticks
    result.append((previous, duration))
    return tuple(result)


def _local(horizon, events, start, span):
    change = [0] * (span + 1)
    if start:
        for a, b, weight in events:
            change[a - start] += weight
            change[b - start] -= weight
    else:
        for a, b, weight in events:
            change[a] += weight
            change[b] -= weight
    change.pop()  # No tick begins at the exclusive right boundary.
    levels = accumulate(change)
    if span <= _BLOCK:
        return _finish(Counter(levels), [], horizon - span)

    counts = Counter()
    partial = []
    for _ in range(0, span, _BLOCK):
        counts.update(islice(levels, _BLOCK))
        if len(counts) >= _BLOCK:
            partial.extend(counts.items())
            counts.clear()
    return _finish(counts, partial, horizon - span)


def _sweep(horizon, events):
    # The two sorts share the original immutable event records.
    starts = iter(sorted(events, key=itemgetter(0)))
    stops = iter(sorted(events, key=itemgetter(1)))
    sentinel = (horizon + 1, horizon + 1, 0)
    a, _, add = next(starts)
    _, b, remove = next(stops)
    counts = {}
    get = counts.get
    partial = []
    level = previous = 0
    while b <= horizon:
        if a <= b:
            when, change = a, add
            a, _, add = next(starts, sentinel)
        else:
            when, change = b, -remove
            _, b, remove = next(stops, sentinel)
        if when != previous:
            counts[level] = get(level, 0) + (when - previous)
            previous = when
            if len(counts) >= _BLOCK:
                partial.extend(counts.items())
                counts.clear()
        level += change
    return _finish(counts, partial, horizon - previous)


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        a, b, weight = events[0]
        length = b - a
        if not weight or not length:
            return ((0, horizon),)
        if length == horizon:
            return ((weight, length),)
        busy, idle = (weight, length), (0, horizon - length)
        return (idle, busy) if weight > 0 else (busy, idle)

    limit = 4 * n
    if horizon <= limit:
        return _local(horizon, events, 0, horizon)

    # Reject a wide span cheaply. Only the exact extrema can authorize a grid.
    left, right, _ = events[0]
    a, b, _ = events[-1]
    if max(right, b) - min(left, a) <= limit:
        start = min(events, key=itemgetter(0))[0]
        span = max(events, key=itemgetter(1))[1] - start
        if span <= limit:
            return _local(horizon, events, start, span)
    return _sweep(horizon, events)
