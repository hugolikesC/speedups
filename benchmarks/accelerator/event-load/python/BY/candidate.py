"""Exact duration histograms for half-open intervals of signed load."""

from operator import itemgetter


_KEY_LIMIT = 512


def _few(horizon, delta):
    """A bounded number of boundaries implies few observed levels too."""
    totals = {}
    level = last = 0
    for time in sorted(delta):
        change = delta[time]
        if change:
            if time > last:
                totals[level] = totals.get(level, 0) + (time - last)
                last = time
            level += change
    if last < horizon:
        totals[level] = totals.get(level, 0) + (horizon - last)
    return tuple(sorted(totals.items()))


def _sweep(horizon, ordered, storage):
    """Accumulate common levels and reuse spent input slots for the rest."""
    totals = {}
    used = last = level = 0
    for time, change in ordered:
        if not change:
            continue
        if time != last:
            span = time - last
            old = totals.get(level, 0)
            if old or len(totals) < _KEY_LIMIT:
                totals[level] = old + span
            else:
                # Each consumed slot can produce at most one positive span.
                storage[used] = (level, span)
                used += 1
            last = time
        level += change
    if last < horizon:
        totals[level] = totals.get(level, 0) + (horizon - last)
    if not used:
        return tuple(sorted(totals.items()))

    # The tail may share a level with a spilled span. Merge all equal keys.
    del storage[used:]
    storage.extend(totals.items())
    storage.sort(key=itemgetter(0))
    write = 0
    for pair in storage:
        if write and storage[write - 1][0] == pair[0]:
            storage[write - 1] = (pair[0], storage[write - 1][1] + pair[1])
        else:
            storage[write] = pair
            write += 1
    del storage[write:]
    return tuple(storage)


def solve(horizon, events):
    if horizon == 0:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, load = events[0]
        span = b - a
        if not span or not load:
            return ((0, horizon),)
        if span == horizon:
            return ((load, span),)
        idle = (0, horizon - span)
        active = (load, span)
        return (active, idle) if load < 0 else (idle, active)

    if horizon <= len(events):
        changes = [0] * (horizon + 1)
        for a, b, load in events:
            if a != b and load:
                changes[a] += load
                changes[b] -= load
        return _sweep(horizon, enumerate(changes), changes)

    delta = {}
    remaining = iter(events)
    for a, b, load in remaining:
        if a != b and load:
            delta[a] = delta.get(a, 0) + load
            delta[b] = delta.get(b, 0) - load
            if len(delta) > _KEY_LIMIT:
                break
    else:
        return _few(horizon, delta)

    # Keep the compressed prefix. Later ties need no secondary sort key.
    points = list(delta.items())
    push = points.append
    for a, b, load in remaining:
        if a != b and load:
            push((a, load))
            push((b, -load))
    points.sort(key=itemgetter(0))
    return _sweep(horizon, points, points)
