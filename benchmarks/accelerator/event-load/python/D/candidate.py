"""Exact time at each net load, including idle intervals."""

from operator import itemgetter


def _unique(horizon, net):
    # A single table fits. Sort only the interior times with actual changes.
    load = net.pop(0, 0)
    net.pop(horizon, None)
    times = [t for t, change in net.items() if change]
    if not times:
        return ((load, horizon),)
    times.sort()
    last = 0
    durations = {}
    get = durations.get
    for time in times:
        durations[load] = get(load, 0) + (time - last)
        load += net[time]
        last = time
    durations[load] = get(load, 0) + (horizon - last)
    return tuple(sorted(durations.items()))


def _sweep(horizon, changes, limit):
    # Equal times in different batches are adjacent. Apply their changes
    # without attributing any time to the intermediate loads.
    durations = {}
    get = durations.get
    pieces = []
    last = load = 0
    for time, change in changes:
        if change:
            if time != last:
                durations[load] = get(load, 0) + (time - last)
                if len(durations) > limit:
                    pieces.extend(durations.items())
                    durations.clear()
                last = time
            load += change
    if last < horizon:
        durations[load] = get(load, 0) + (horizon - last)
    if not pieces:
        return tuple(sorted(durations.items()))

    # The same load may have accumulated durations in several batches.
    pieces.extend(durations.items())
    pieces.sort(key=itemgetter(0))
    ordered = iter(pieces)
    load, length = next(ordered)
    result = []
    for key, span in ordered:
        if key == load:
            length += span
        else:
            result.append((load, length))
            load, length = key, span
    result.append((load, length))
    return tuple(result)


def solve(horizon, events):
    """Measure the duration of each observed load in increasing load order."""
    if horizon == 0:
        return ()
    n = len(events)
    if n == 0:
        return ((0, horizon),)
    if n == 1:
        a, b, weight = events[0]
        length = b - a
        if not weight or not length:
            return ((0, horizon),)
        used = (weight, length)
        if length == horizon:
            return (used,)
        idle = (0, horizon - length)
        return (idle, used) if weight > 0 else (used, idle)

    # A logarithmic bound on table sizes limits the cost of hash collisions.
    limit = n.bit_length() << 8
    if horizon <= 2 * n:
        delta = [0] * (horizon + 1)
        for a, b, weight in events:
            delta[a] += weight
            delta[b] -= weight
        return _sweep(horizon, enumerate(delta), limit)

    net = {}
    get = net.get
    points = []
    for a, b, weight in events:
        if weight and a != b:
            net[a] = get(a, 0) + weight
            net[b] = get(b, 0) - weight
            if len(net) > limit:
                points.extend(net.items())
                net.clear()
    if not points:
        return _unique(horizon, net)
    points.extend(net.items())
    points.sort(key=itemgetter(0))
    return _sweep(horizon, points, limit)
