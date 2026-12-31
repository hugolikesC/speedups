"""Exact load durations on a half-open timeline."""


def solve(horizon, events):
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)

    totals = {}
    prior = totals.get
    pieces = []
    last = 0
    if horizon <= 2 * len(events):
        changes = [0] * (horizon + 1)
        for start, stop, load in events:
            changes[start] += load
            changes[stop] -= load
        level = changes[0]
        for tick in range(1, horizon):
            delta = changes[tick]
            if delta:
                old = prior(level, 0)
                totals[level] = old + (tick - last)
                if not old and len(totals) == 8192:
                    pieces.extend(totals.items())
                    totals.clear()
                level += delta
                last = tick
        del changes
    else:
        points = []
        append = points.append
        bias = 1 << 20
        mask = (1 << 21) - 1
        level = 0
        for start, stop, load in events:
            if load and start != stop:
                if start:
                    append((start << 21) + (bias + load))
                else:
                    level += load
                if stop != horizon:
                    append((stop << 21) + (bias - load))
        points.sort()
        for point in points:
            tick = point >> 21
            if tick != last:
                old = prior(level, 0)
                totals[level] = old + (tick - last)
                if not old and len(totals) == 8192:
                    pieces.extend(totals.items())
                    totals.clear()
                last = tick
            level += (point & mask) - bias
        del append, points

    totals[level] = prior(level, 0) + (horizon - last)
    if not pieces:
        return tuple(sorted(totals.items()))

    # The dictionary is bounded even if distinct loads hash identically.
    pieces.extend(totals.items())
    pieces.sort()
    # Compact only the already-read prefix, reusing unique pairs.
    written = 0
    previous = None
    for pair in pieces:
        if pair[0] == previous:
            pieces[written - 1] = (previous, pieces[written - 1][1] + pair[1])
        else:
            previous = pair[0]
            pieces[written] = pair
            written += 1
    del pieces[written:]
    return tuple(pieces)
