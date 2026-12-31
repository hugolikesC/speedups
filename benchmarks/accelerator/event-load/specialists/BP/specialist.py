"""Exact staging occupancy from independent weekly boundary tables."""


def _combined(events):
    changes = {}
    get = changes.get
    for start, stop, size in events:
        changes[start] = get(start, 0) + size
        changes[stop] = get(stop, 0) - size
    return (changes,)


def _weekly(events, week):
    # Sessions arrive together, so normally the previous table is still live.
    tables = {}
    first = after = 0
    for start, stop, size in events:
        if start < first or start >= after:
            first = start - start % week
            after = first + week
            local = tables.setdefault(first, {})
            get = local.get
        local[start] = get(start, 0) + size
        if stop <= after:
            local[stop] = get(stop, 0) - size
        elif stop <= after + week:
            # A pending review can carry a folder into the next week.
            local[after] = get(after, 0) - size
            following = tables.setdefault(after, {})
            following[after] = following.get(after, 0) + size
            following[stop] = following.get(stop, 0) - size
        else:
            # A longer retention policy needs a general sweep.
            return _combined(events)
    return tables.values()


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        start, stop, size = events[0]
        span = stop - start
        if not span or not size:
            return ((0, horizon),)
        if span == horizon:
            return ((size, span),)
        idle, busy = (0, horizon - span), (size, span)
        return (idle, busy) if size > 0 else (busy, idle)

    durations = {}
    get = durations.get
    week = 7 * 1440
    if horizon <= week and horizon <= 2 * n:
        # On a short crowded clock there are at most 2n + 1 array entries.
        changes = [0] * (horizon + 1)
        for start, stop, size in events:
            changes[start] += size
            changes[stop] -= size
        previous = load = 0
        for t, change in enumerate(changes):
            if change:
                if load:
                    durations[load] = get(load, 0) + (t - previous)
                previous = t
                load += change
    else:
        if horizon <= week or n <= 15:
            tables = _combined(events)
        else:
            tables = _weekly(events, week)
        for changes in tables:
            previous = load = 0
            for t in sorted(changes):
                if load:
                    durations[load] = get(load, 0) + (t - previous)
                previous = t
                load += changes[t]

    idle = horizon - sum(durations.values())
    if idle:
        durations[0] = idle
    return tuple(sorted(durations.items()))
