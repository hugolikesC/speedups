"""Histogram of concurrent copies on loan over a rounded library calendar."""

from sys import hash_info


# Per weekday, allow three hour-long checkout windows, twelve class slots
# and three return scans. Rounding can only reduce the number of boundaries.
_BOUNDARIES = 3 * 60 * (3 * 60 + 12 + 3)
_MINUTES = 40 * 7 * 1440


def solve(horizon, events):
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)

    if horizon <= min(2 * len(events), _BOUNDARIES):
        changes = [0] * (horizon + 1)
        for start, end, copies in events:
            changes[start] += copies
            changes[end] -= copies
        times = range(horizon + 1)
    elif horizon < hash_info.modulus:
        changes = {}
        lookup = changes.get
        for start, end, copies in events:
            changes[start] = lookup(start, 0) + copies
            changes[end] = lookup(end, 0) - copies
        times = sorted(changes)
    else:
        return _minute_grid(horizon, events)
    return _histogram(horizon, times, changes, False)


def _minute_grid(horizon, events):
    # On narrow Python builds, many large times can hash identically.
    # At this resolution rounding back to a calendar minute is exact.
    changes = {}
    lookup = changes.get
    half = horizon // 2
    for start, end, copies in events:
        a = (start * _MINUTES + half) // horizon
        b = (end * _MINUTES + half) // horizon
        changes[a] = lookup(a, 0) + copies
        changes[b] = lookup(b, 0) - copies
    return _histogram(horizon, sorted(changes), changes, True)


def _histogram(horizon, times, changes, by_minute):
    borrowed = previous = 0
    durations = {}
    get = durations.get
    for key in times:
        delta = changes[key]
        if delta:
            time = (key * horizon + _MINUTES // 2) // _MINUTES if by_minute else key
            if time > previous:
                durations[borrowed] = get(borrowed, 0) + time - previous
                previous = time
            borrowed += delta
    if previous < horizon:
        durations[0] = get(0, 0) + horizon - previous
    return tuple(sorted(durations.items()))
