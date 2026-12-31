"""Duration by combined demand for the workshop's kiln meter export."""

from collections import Counter
from itertools import accumulate


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)

    if n <= 4:
        # One firing is nested, from the fan down to the final heater.
        # Rounding can flatten a layer without changing containment.
        level = 0
        width = horizon
        rows = []
        for i in ((0,) if n == 1 else (1, 0, 2, 3)):
            if i >= n:
                break
            start, end, power = events[i]
            inner = end - start
            if width > inner:
                rows.append((level, width - inner))
            width = inner
            level += power
        if width:
            rows.append((level, width))
        return tuple(rows)

    # Four meter records per firing, at most six firings per nominal
    # day. Only coarse clocks can shorten this nominal day count.
    quarters = 96 * ((n + 23) // 24)
    if horizon <= quarters:
        changes = [0] * (horizon + 1)
        for start, end, power in events:
            changes[start] += power
            changes[end] -= power
        changes.pop()
        return tuple(sorted(Counter(accumulate(changes)).items()))

    spacing, remainder = divmod(horizon, quarters)
    if not remainder:
        # Each quarter contributes exactly the same number of ticks.
        changes = [0] * (quarters + 1)
        for start, end, power in events:
            changes[start // spacing] += power
            changes[end // spacing] -= power
        changes.pop()
        counts = Counter(accumulate(changes))
        return tuple((level, count * spacing) for level, count in sorted(counts.items()))

    # Distinct rounded quarter boundaries are at least spacing apart.
    # Round the bucket width DOWN to a power of two. No two distinct
    # boundaries can share a bucket, even when the clock is uneven.
    shift = spacing.bit_length() - 1
    size = (horizon >> shift) + 1
    times = [0] * size
    changes = [0] * size
    for start, end, power in events:
        i = start >> shift
        j = end >> shift
        times[i] = start
        times[j] = end
        changes[i] += power
        changes[j] -= power

    # Boundary zero has no preceding duration. Subsequent timestamps
    # are scanned in order, using their exact values for all widths.
    level = 0 if times[0] else changes[0]
    previous = 0
    totals = {}
    get = totals.get
    for time in filter(None, times):
        totals[level] = get(level, 0) + (time - previous)
        level += changes[time >> shift]
        previous = time
    if previous < horizon:
        totals[level] = get(level, 0) + (horizon - previous)
    return tuple(sorted(totals.items()))
