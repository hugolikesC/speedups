"""Duration of each spare-slot balance across rendering launches."""

# Each batch has at most 120 records plus a tail of at most 15.
# Jobs from at most two launches and leases from at most three overlap.
_MAX_FREE = 3 * 16 + 2 * 12
_MAX_SHORT = 2 * (120 + 15 - 2) * 4
_LEVELS = _MAX_FREE + _MAX_SHORT + 1


def _by_key(horizon, changes, points):
    """Avoid scanning a fixed histogram when only a few endpoints exist."""
    totals = {}
    get = totals.get
    previous = balance = 0
    for t in points:
        if t != previous:
            totals[balance] = get(balance, 0) + (t - previous)
        balance += changes[t]
        previous = t
    if previous < horizon:
        totals[balance] = get(balance, 0) + (horizon - previous)
    return tuple(sorted(totals.items()))


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        a, b, w = events[0]
        width = b - a
        if not width or not w:
            return ((0, horizon),)
        if width == horizon:
            return ((w, width),)
        idle = (0, horizon - width)
        return (idle, (w, width)) if w > 0 else ((w, width), idle)

    # Coarse calendars can collapse most preview jobs into empty intervals.
    # Use at most one indexed change per event plus the closing boundary.
    if horizon <= n and horizon <= 4096:
        changes = [0] * (horizon + 1)
        for a, b, w in events:
            if a != b:
                changes[a] += w
                changes[b] -= w
        points = range(horizon + 1)
    else:
        changes = {}
        get = changes.get
        for a, b, w in events:
            if a != b:
                changes[a] = get(a, 0) + w
                changes[b] = get(b, 0) - w
        points = sorted(changes)

    if len(points) < _LEVELS // 2:
        return _by_key(horizon, changes, points)

    # Reverse the index so that typical balances use small positive indices.
    # All changes at a given time apply together after the preceding span.
    durations = [0] * _LEVELS
    index = _MAX_FREE
    previous = 0
    for t in points:
        durations[index] += t - previous
        index -= changes[t]
        if index < 0 or index >= _LEVELS:
            return _by_key(horizon, changes, points)
        previous = t
    durations[index] += horizon - previous
    return tuple((v, d) for v, d in enumerate(reversed(durations), -_MAX_SHORT) if d)
