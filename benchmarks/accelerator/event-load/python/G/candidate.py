"""Exact time at each signed load on a half-open timeline."""

from operator import itemgetter


def _window(horizon, events, limit):
    """Find a bounded dense window, abandoning the scan when too wide."""
    if horizon <= limit:
        return 0, horizon
    low, high, _ = events[0]
    if high - low > limit:
        return 0, horizon
    for start, end, _ in events:
        if start < low:
            low = start
        if end > high:
            high = end
        if high - low > limit:
            return 0, horizon
    return low, high - low


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        a, b, weight = events[0]
        width = b - a
        if not width or not weight:
            return ((0, horizon),)
        if width == horizon:
            return ((weight, width),)
        idle = (0, horizon - width)
        busy = (weight, width)
        return (idle, busy) if weight > 0 else (busy, idle)

    origin, span = _window(horizon, events, 2 * n)
    if not span:
        return ((0, horizon),)

    # Each bucket retains one level. A collision merely starts another
    # partial total. No probing, resizing or hash assumptions are needed.
    capacity = min(span + 1, 2 * n + 1) | 1
    buckets = [None] * capacity
    parts = []
    collision = False

    def record(level, duration):
        nonlocal collision
        index = level % capacity
        row = buckets[index]
        if row is not None and row[0] == level:
            row[1] += duration
        else:
            if row is not None:
                collision = True
            row = [level, duration]
            buckets[index] = row
            parts.append(row)

    previous = level = 0
    if span <= 2 * n:
        changes = [0] * (span + 1)
        if origin:
            for a, b, weight in events:
                changes[a - origin] += weight
                changes[b - origin] -= weight
        else:
            for a, b, weight in events:
                changes[a] += weight
                changes[b] -= weight
        for time, delta in enumerate(changes, origin):
            if delta:
                if time != previous:
                    record(level, time - previous)
                previous = time
                level += delta
    else:
        # Sort references to the original triples twice. Drain all starts
        # through each end, including zero-length intervals at that end.
        starts = iter(sorted(events, key=itemgetter(0)))
        sentinel = (horizon + 1, 0, 0)
        start, _, entering = next(starts)
        for _, end, leaving in sorted(events, key=itemgetter(1)):
            while start <= end:
                if start != previous:
                    record(level, start - previous)
                    previous = start
                level += entering
                start, _, entering = next(starts, sentinel)
            if end != previous:
                record(level, end - previous)
                previous = end
            level -= leaving
    if previous != horizon:
        record(level, horizon - previous)

    parts.sort(key=itemgetter(0))
    if not collision:
        return tuple(map(tuple, parts))
    result = []
    key, total = parts[0]
    for i in range(1, len(parts)):
        value, duration = parts[i]
        if value == key:
            total += duration
        else:
            result.append((key, total))
            key, total = value, duration
    result.append((key, total))
    return tuple(result)
