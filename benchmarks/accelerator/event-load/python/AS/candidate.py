"""Duration of each signed load on one half-open timeline."""

from operator import itemgetter


def _local(events, base, width, gap=0):
    # None distinguishes an untouched slot from a delta cancelled to zero.
    changes = [None] * width
    split = width // 2
    end_base = base + gap
    touched = []
    add = touched.append
    for a, b, weight in events:
        if not weight or a == b:
            continue
        i, j = a - base, b - end_base
        # In the two-window layout, starts and ends must lie on opposite
        # sides of the split. No unrepresented endpoint is allowed.
        if i < 0 or j >= width or (gap and not i < split <= j):
            return None
        old = changes[i]
        if old is None:
            add(i)
            changes[i] = weight
        else:
            changes[i] = old + weight
        old = changes[j]
        if old is None:
            add(j)
            changes[j] = -weight
        else:
            changes[j] = old - weight

    # Scanning every slot can be wasteful even in a bounded window.
    if 3 * len(touched) < width:
        touched.sort()
        points = zip(touched, map(changes.__getitem__, touched))
    else:
        points = enumerate(changes)
    if gap:
        # Restore the true time before measuring any duration.
        return ((t if t < split else t+gap, w) for t, w in points if w)
    return points


def _wide(events):
    # Aggregate repeated far-apart boundaries until the table fills.
    # Then pass all remaining endpoints to the sorter directly.
    remaining = iter(events)
    grouped = {}
    get = grouped.get
    for a, b, weight in remaining:
        if not weight or a == b:
            continue
        grouped[a] = get(a, 0) + weight
        grouped[b] = get(b, 0) - weight
        if len(grouped) >= 512:
            break
    points = list(grouped.items())
    append = points.append
    for a, b, weight in remaining:
        if weight and a != b:
            append((a, weight))
            append((b, -weight))
    points.sort(key=itemgetter(0))
    return points


def _merge(pairs):
    pairs.sort(key=itemgetter(0))
    count = 0
    previous = None
    for pair in pairs:
        level = pair[0]
        if level != previous:
            pairs[count] = pair
            count += 1
            previous = level
        else:
            pairs[count-1] = (level, pairs[count-1][1] + pair[1])
    del pairs[count:]
    return tuple(pairs)


def solve(horizon, events):
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    n = len(events)
    if n == 1:
        a, b, load = events[0]
        width = b - a
        if not load or not width:
            return ((0, horizon),)
        if width == horizon:
            return ((load, width),)
        active = (load, width)
        idle = (0, horizon - width)
        return (active, idle) if load < 0 else (idle, active)

    base = 0
    if horizon <= n:
        changes = [0] * (horizon + 1)
        for a, b, weight in events:
            changes[a] += weight
            changes[b] -= weight
        points = enumerate(changes)
    elif horizon <= 4*n:
        points = _local(events, 0, horizon+1)
    else:
        # Three probes only select an attempt. Every index is checked.
        first, mid, last = events[0], events[n//2], events[-1]
        lo = min(first[0], mid[0], last[0])
        hi = max(first[1], mid[1], last[1])
        if hi - lo <= 4*n:
            base = max(0, min(horizon - 4*n, (lo + hi)//2 - 2*n))
            points = _local(events, base, 4*n + 1)
        else:
            # Two independent bands are useful when staggered starts and
            # staggered finishes surround a long period of full occupancy.
            latest = max(first[0], mid[0], last[0])
            earliest = min(first[1], mid[1], last[1])
            points = None
            if latest-lo <= 2*n and hi-earliest <= 2*n:
                base = max(0, (lo + latest)//2 - n)
                second = min(horizon - 2*n, (earliest + hi)//2 - n)
                gap = second - base - (2*n + 1)
                if gap >= 0:
                    points = _local(events, base, 4*n + 2, gap)
        if points is None:
            base = 0
            points = _wide(events)

    # Times inside a local window are relative to base. The initial
    # coordinate can be negative, preserving idle time before the window.
    previous = -base
    level = 0
    totals = {}
    get = totals.get
    partials = []
    for at, change in points:
        if not change:
            continue
        if at != previous:
            totals[level] = get(level, 0) + (at - previous)
            previous = at
            if len(totals) >= 1024:
                partials.extend(totals.items())
                totals.clear()
        level += change
    del points
    tail = horizon - base - previous
    if tail:
        totals[0] = get(0, 0) + tail
    if not partials:
        return tuple(sorted(totals.items()))
    partials.extend(totals.items())
    return _merge(partials)
