"""Exact load durations for a single batch of signed intervals."""

from operator import itemgetter


def solve(horizon, events):
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, load = events[0]
        length = b - a
        if not load or not length:
            return ((0, horizon),)
        if length == horizon:
            return ((load, length),)
        idle = (0, horizon - length)
        busy = (load, length)
        return (busy, idle) if load < 0 else (idle, busy)

    # Keep the original triples for starts. Only the time and last field
    # matter during the sweep, so only departures need new triples.
    points = [(b, 0, -w) for a, b, w in events if w and a != b]
    size = len(points)
    if not size:
        return ((0, horizon),)
    if size == len(events):
        points.extend(events)
    else:
        points.extend(e for e in events if e[2] and e[0] != e[1])

    first = itemgetter(0)
    points.sort(key=first)
    width = len(points) + 1
    slots = [None] * width
    parts = []
    collided = False
    load = 0

    # Fold the idle suffix into the idle prefix. The net change over
    # all endpoints is zero, so these two gaps have the same load.
    previous = points[-1][0] - horizon
    for time, _, change in points:
        if time != previous:
            duration = time - previous
            previous = time
            index = load % width
            row = slots[index]
            if row is None:
                row = [load, duration]
                slots[index] = row
                parts.append(row)
            elif row[0] == load:
                row[1] += duration
            else:
                # Never probe a chain. Combine these pieces after sorting.
                parts.append((load, duration))
                collided = True
        load += change

    del points, slots
    parts.sort(key=first)
    if not collided:
        return tuple(map(tuple, parts))

    ordered = iter(parts)
    level, total = next(ordered)
    result = []
    for value, duration in ordered:
        if level == value:
            total += duration
        else:
            result.append((level, total))
            level, total = value, duration
    result.append((level, total))
    return tuple(result)
