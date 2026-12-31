"""Exact durations by signed load on a half-open timeline."""

from operator import itemgetter


# Bound each dictionary independently of the event count, even for keys
# with unusually long probe sequences. Spill partial sums only when full.
_LIMIT = 1024


def _spill(bins, parts):
    parts.extend(bins.items())
    bins.clear()


def _finish(bins, parts):
    if not parts:
        return tuple(sorted(bins.items()))
    parts.extend(bins.items())
    parts.sort(key=itemgetter(0))
    it = iter(parts)
    previous = next(it)
    result = []
    for pair in it:
        if pair[0] == previous[0]:
            previous = previous[0], previous[1] + pair[1]
        else:
            result.append(previous)
            previous = pair
    result.append(previous)
    return tuple(result)


def _dense(horizon, events):
    changes = [0] * (horizon + 1)
    for a, b, weight in events:
        changes[a] += weight
        changes[b] -= weight
    # Force a final boundary. Its outgoing load is never observed.
    changes[horizon] = 1
    bins = {}
    get = bins.get
    parts = []
    level = last = 0
    for t, delta in enumerate(changes):
        if not delta:
            continue
        if t != last:
            bins[level] = get(level, 0) + (t - last)
            if len(bins) >= _LIMIT:
                _spill(bins, parts)
            last = t
        level += delta
    return _finish(bins, parts)


def solve(horizon, events):
    """Return sorted (net load, duration) pairs for exactly the observed levels."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, weight = events[0]
        width = b - a
        if not width or not weight:
            return ((0, horizon),)
        if width == horizon:
            return ((weight, width),)
        rest = (0, horizon - width)
        active = (weight, width)
        return (active, rest) if weight < 0 else (rest, active)
    if horizon <= 2 * len(events):
        return _dense(horizon, events)

    # Sort references to the input triples. The sentinel closes the last
    # span and keeps the ending iterator alive through the last start.
    starts = [e for e in events if e[0] < e[1] and e[2]]
    starts.append((horizon, horizon, 0))
    starts.sort(key=itemgetter(0))
    bins = {}
    get = bins.get
    parts = []

    # Until the first overlap the entire interval belongs to its own
    # load. All gaps together are elapsed time minus occupied time.
    occupied = 0
    for i in range(len(starts) - 1):
        a, b, weight = starts[i]
        if b > starts[i + 1][0]:
            break
        width = b - a
        occupied += width
        bins[weight] = get(weight, 0) + width
        if len(bins) >= _LIMIT:
            _spill(bins, parts)
    else:
        if occupied < horizon:
            bins[0] = horizon - occupied
        return _finish(bins, parts)

    if i:
        del starts[:i]
    last = starts[0][0]
    if occupied < last:
        bins[0] = last - occupied
        if len(bins) >= _LIMIT:
            _spill(bins, parts)
    level = 0
    ends = iter(sorted(starts, key=itemgetter(1)))
    end = next(ends)
    for a, _, weight in starts:
        # Starts at a precede all ends at a. Equal timestamps cannot
        # contribute any duration, even if the temporary load is new.
        while end[1] < a:
            t = end[1]
            if t != last:
                bins[level] = get(level, 0) + (t - last)
                if len(bins) >= _LIMIT:
                    _spill(bins, parts)
                last = t
            level -= end[2]
            end = next(ends)
        if a != last:
            bins[level] = get(level, 0) + (a - last)
            if len(bins) >= _LIMIT:
                _spill(bins, parts)
            last = a
        level += weight
    return _finish(bins, parts)
