"""Exact duration by net load on a half-open integer timeline."""

from itertools import islice


def _sparse(events):
    # Keep a bounded table while identical endpoints are common. A pair
    # can cross the limit by one key. Never replay an event on a switch.
    points = []
    block = {}
    get = block.get
    count = 0
    limit = 128
    source = iter(events)
    for start, end, load in source:
        if not load or start == end:
            continue
        block[start] = get(start, 0) + load
        block[end] = get(end, 0) - load
        count += 2
        if len(block) < limit:
            continue
        compressed = 4 * len(block) <= 3 * count
        if compressed and limit < 2048:
            limit *= 4
            continue
        points.extend(block.items())
        if not compressed:
            # Low reuse. Append a bounded run directly, then try again with
            # a wider sample to catch a change or a larger repeating set.
            append = points.append
            for start, end, load in islice(source, 8 * limit):
                if load and start != end:
                    append((start, load))
                    append((end, -load))
            limit = min(2048, 4 * limit)
        block.clear()
        count = 0

    if not points:
        return sorted(block.items())
    points.extend(block.items())
    points.sort()
    return points


def _combine(parts):
    # Adjacent equal loads after sorting are partial totals from different
    # blocks. The write index never passes the item being read.
    parts.sort()
    used = 0
    for pair in parts:
        if used and parts[used-1][0] == pair[0]:
            parts[used-1] = (pair[0], parts[used-1][1] + pair[1])
        else:
            parts[used] = pair
            used += 1
    del parts[used:]
    return tuple(parts)


def solve(horizon, events):
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, load = events[0]
        width = b - a
        if not width or not load:
            return ((0, horizon),)
        if width == horizon:
            return ((load, width),)
        idle = (0, horizon - width)
        return ((load, width), idle) if load < 0 else (idle, (load, width))

    if horizon <= 3 * len(events):
        delta = [0] * (horizon + 1)
        for start, end, load in events:
            if load and start != end:
                delta[start] += load
                delta[end] -= load
        changes = enumerate(delta)
    else:
        changes = _sparse(events)

    previous = level = 0
    totals = {}
    get = totals.get
    parts = []
    for time, change in changes:
        if not change:
            continue
        if time != previous:
            totals[level] = get(level, 0) + (time - previous)
            previous = time
            if len(totals) == 2048:
                parts.extend(totals.items())
                totals.clear()
        level += change
    if previous < horizon:
        totals[level] = get(level, 0) + (horizon - previous)
    if not parts:
        return tuple(sorted(totals.items()))
    parts.extend(totals.items())
    return _combine(parts)
