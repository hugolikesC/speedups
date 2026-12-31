"""Duration of each signed load on a half-open timeline."""


def _first(pair):
    return pair[0]


def _changes(horizon, events):
    """Keep the endpoint storage local to the sweep."""
    if horizon <= 3 * len(events):
        delta = [0] * (horizon + 1)
        for a, b, load in events:
            delta[a] += load
            delta[b] -= load
        return enumerate(delta)

    points = []
    append = points.append
    for a, b, load in events:
        if a < b and load:
            append((a, load))
            append((b, -load))
    points.sort(key=_first)
    return points


def _merge(pieces):
    """Combine the independent partial histograms in increasing load order."""
    low = min(pieces)[0]
    span = max(pieces)[0] - low + 1
    if span <= 2 * len(pieces):
        bins = [0] * span
        for level, duration in pieces:
            bins[level - low] += duration
        return tuple((i, d) for i, d in enumerate(bins, low) if d)

    pieces.sort(key=_first)
    used = 0
    for pair in pieces:
        # Only replace entries already visited, leaving the list length intact.
        if used and pieces[used - 1][0] == pair[0]:
            pieces[used - 1] = (pair[0], pieces[used - 1][1] + pair[1])
        else:
            pieces[used] = pair
            used += 1
    del pieces[used:]
    return tuple(pieces)


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        a, b, load = events[0]
        if not load or a == b:
            return ((0, horizon),)
        busy = b - a
        if busy == horizon:
            return ((load, busy),)
        free = horizon - busy
        if load < 0:
            return ((load, busy), (0, free))
        return ((0, free), (load, busy))
    if n == 2:
        a, b, u = events[0]
        c, d, v = events[1]
        both = max(0, min(b, d) - max(a, c))
        left, right = b - a - both, d - c - both
        idle = horizon - left - right - both
        counts = {}
        if idle:
            counts[0] = idle
        if left:
            counts[u] = counts.get(u, 0) + left
        if right:
            counts[v] = counts.get(v, 0) + right
        if both:
            counts[u + v] = counts.get(u + v, 0) + both
        return tuple(sorted(counts.items()))

    counts = {}
    get = counts.get
    pieces = []
    previous = level = 0
    for time, change in _changes(horizon, events):
        if not change:
            continue
        # Only the first change at a time can finish a nonempty interval.
        if time != previous:
            counts[level] = get(level, 0) + (time - previous)
            # Bound the dictionary even when keys probe the same slots.
            if len(counts) == 512:
                pieces.extend(counts.items())
                counts.clear()
            previous = time
        level += change

    # Every event has ended, including any with cancelling endpoint changes.
    if previous < horizon:
        counts[0] = get(0, 0) + (horizon - previous)
    if not pieces:
        return tuple(sorted(counts.items()))
    pieces.extend(counts.items())
    return _merge(pieces)
