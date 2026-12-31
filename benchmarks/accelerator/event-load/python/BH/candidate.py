"""Exact load durations from two ordered streams of event references."""

from operator import itemgetter


def _shared_prefix(horizon, events):
    """Try a bounded prefix of endpoint changes before sorting long inputs."""
    limit = min(2048, len(events) // 8)
    changes = {}
    old = changes.get
    for used, (a, b, weight) in enumerate(events, 1):
        if a == b or not weight:
            continue
        changes[a] = old(a, 0) + weight
        if b != horizon:
            changes[b] = old(b, 0) - weight
        if len(changes) >= limit:
            # Keep the original rows unless the prefix shrinks by over half.
            if used <= 2 * len(changes):
                return events
            break

    # A change at time t is equivalent to a contribution on [t, horizon).
    # Individually these synthetic weights may exceed the input weight bound.
    reduced = [(t, horizon, delta) for t, delta in changes.items() if delta]
    reduced.extend(events[used:])
    return reduced


def _merge(parts):
    """Combine partial totals from independently bounded dictionaries."""
    parts.sort(key=itemgetter(0))
    result = []
    previous = None
    for pair in parts:
        load, duration = pair
        if load == previous:
            result[-1] = (load, result[-1][1] + duration)
        else:
            result.append(pair)
            previous = load
    return tuple(result)


def solve(horizon, events):
    """Return the duration of each observed net load in increasing load order."""
    if not horizon:
        return ()
    if len(events) >= 128:
        events = _shared_prefix(horizon, events)
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, weight = events[0]
        length = b - a
        if not length or not weight:
            return ((0, horizon),)
        if length == horizon:
            return ((weight, length),)
        idle = (0, horizon - length)
        busy = (weight, length)
        return (busy, idle) if weight < 0 else (idle, busy)

    starts = iter(sorted(events, key=itemgetter(0)))
    stops = iter(sorted(events, key=itemgetter(1)))
    a, _, gain = next(starts)
    _, b, loss = next(stops)
    finish = (horizon, horizon, 0)
    totals = {}
    lookup = totals.get
    parts = []
    load = previous = 0
    while previous < horizon:
        if a < b:
            boundary = a
            after = load + gain
            a, _, gain = next(starts, finish)
        else:
            boundary = b
            after = load - loss
            _, b, loss = next(stops, finish)

        # Tied endpoints have no span between them. Only the load before
        # the first change and the load after the last can occupy time.
        if previous != boundary:
            totals[load] = lookup(load, 0) + (boundary - previous)
            previous = boundary
            if len(totals) == 4096:
                parts.extend(totals.items())
                totals.clear()
        load = after

    if not parts:
        return tuple(sorted(totals.items()))
    parts.extend(totals.items())
    return _merge(parts)
