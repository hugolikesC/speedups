"""Exact duration by net load on a half-open timeline."""

from operator import itemgetter


def _boundaries(horizon, events, limit):
    n = len(events)
    if horizon <= n:
        # Only allocate a change array when at most n+1 cells suffice.
        changes = [0] * (horizon + 1)
        for a, b, weight in events:
            changes[a] += weight
            changes[b] -= weight
        return [(t, 0, d) for t, d in enumerate(changes) if d]

    prefix = ()
    if n >= 512:
        # Shared calendars can have very few distinct boundary times.
        # Abandon this path before the hash table can grow large.
        deltas = {}
        get = deltas.get
        for consumed, (a, b, weight) in enumerate(events, 1):
            if weight and a != b:
                deltas[a] = get(a, 0) + weight
                deltas[b] = get(b, 0) - weight
                if len(deltas) > limit:
                    break
        else:
            return [(t, 0, d) for t, d in sorted(deltas.items()) if d]
        # Preserve a heavily repeated prefix when later times spread out.
        # Otherwise re-reading O(limit) rows avoids slicing a long input.
        if consumed > 2 * limit:
            prefix = [(t, 0, d) for t, d in deltas.items() if d]
            events = events[consumed:]

    # Keep the original tuples as start markers. Sorting by time alone
    # leaves equal-time markers together without comparing other fields.
    points = [(b, 0, -w) for a, b, w in events if w and a != b]
    if len(points) == len(events):
        points.extend(events)
    elif points:
        points.extend(row for row in events if row[2] and row[0] != row[1])
    if prefix:
        points.extend(prefix)
    points.sort(key=itemgetter(0))
    return points


def _finish_by_sort(points, remaining, totals, previous, load, horizon):
    # Each duration consumed at least one marker. Replacing only the
    # consumed prefix cannot touch the unread suffix of the iterator.
    used = len(totals)
    points[:used] = totals.items()
    for t, _, change in remaining:
        if t != previous:
            points[used] = (load, t - previous)
            used += 1
            previous = t
        load += change
    del points[used:]
    if previous < horizon:
        points.append((0, horizon - previous))

    # Compact in place. Positive spans let a singleton keep its tuple.
    points.sort(key=itemgetter(0))
    ordered = iter(points)
    first = next(ordered)
    level, duration = first
    written = 0
    for pair in ordered:
        if pair[0] == level:
            duration += pair[1]
            continue
        points[written] = first if duration == first[1] else (level, duration)
        written += 1
        first = pair
        level, duration = pair
    points[written] = first if duration == first[1] else (level, duration)
    del points[written + 1:]
    return tuple(points)


def solve(horizon, events):
    if horizon == 0:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, w = events[0]
        length = b - a
        if not length or not w:
            return ((0, horizon),)
        if length == horizon:
            return ((w, length),)
        idle = (0, horizon - length)
        return ((w, length), idle) if w < 0 else (idle, (w, length))

    limit = 12 * len(events).bit_length()
    points = _boundaries(horizon, events, limit)
    remaining = iter(points)
    totals = {}
    get = totals.get
    previous = load = 0
    for t, _, change in remaining:
        if t == previous:
            load += change
            continue
        # The load before this boundary holds for the whole preceding gap.
        prior = get(load, 0)
        totals[load] = prior + (t - previous)
        previous = t
        load += change
        if not prior and len(totals) >= limit:
            return _finish_by_sort(points, remaining, totals, previous, load, horizon)
    if previous < horizon:
        totals[0] = get(0, 0) + (horizon - previous)
    return tuple(sorted(totals.items()))
