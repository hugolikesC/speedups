"""Exact seat demand on the community bus timetable."""


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if horizon == 1:
        return ((sum(w for a, b, w in events if a < b), 1),)

    # Integer seconds are rounded onto the reporting grid. Adjacent distinct
    # seconds are at least floor(horizon / 57600) ticks apart. A power-of-two
    # bucket no wider than this gap never merges different boundaries.
    shift = max(0, (horizon // 57_600).bit_length() - 1)
    slots = (horizon >> shift) + 1
    times = None
    if slots > 8 * n:
        # Avoid allocating a whole day's index for a short booking log.
        changes = {}
        get = changes.get
        for a, b, seats in events:
            if a != b:
                changes[a] = get(a, 0) + seats
                changes[b] = get(b, 0) - seats
        keys = sorted(changes)
    else:
        changes = [0] * slots
        keys = range(slots)
        if shift:
            times = [0] * slots
            for a, b, seats in events:
                first = a >> shift
                last = b >> shift
                times[first] = a
                times[last] = b
                changes[first] += seats
                changes[last] -= seats
        else:
            for a, b, seats in events:
                if a != b:
                    changes[a] += seats
                    changes[b] -= seats

    # Amendments only reduce a preceding booking on the same interval.
    # Accumulating complete boundaries keeps demand nonnegative. Grow
    # the histogram to the observed peak instead of allocating 4*n cells.
    capacity = min(64, 4 * n + 1)
    durations = [0] * capacity
    level = previous = 0
    for key in keys:
        delta = changes[key]
        if delta:
            time = key if times is None else times[key]
            durations[level] += time - previous
            previous = time
            level += delta
            if level >= capacity:
                larger = max(level + 1, 2 * capacity)
                durations.extend([0] * (larger - capacity))
                capacity = larger
    durations[0] += horizon - previous
    return tuple((value, width) for value, width in enumerate(durations) if width)
