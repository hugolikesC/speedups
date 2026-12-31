"""A timestamp bucket sweep for whole-minute multiplex bookings."""

from collections import Counter
from itertools import accumulate


def _durations(horizon, changes):
    totals = {}
    level = previous = 0
    for tick, delta in changes:
        if tick > previous:
            totals[level] = totals.get(level, 0) + (tick - previous)
            previous = tick
        elif tick < previous:
            return None
        level += delta
    if previous < horizon:
        totals[level] = totals.get(level, 0) + (horizon - previous)
    return tuple(sorted(totals.items()))


def _sorted(horizon, events):
    changes = []
    push = changes.append
    for a, b, w in events:
        if a < b and w:
            push((a, w))
            push((b, -w))
    changes.sort()
    return _durations(horizon, changes)


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if horizon <= 6 * n:
        # Small clocks can have many screenings collapsed onto one tick.
        delta = [0] * (horizon + 1)
        for a, b, w in events:
            delta[a] += w
            delta[b] -= w
        delta.pop()
        return tuple(sorted(Counter(accumulate(delta)).items()))

    # One venue day per 540 records, rounded up. The latest tick of
    # one source minute and earliest tick of the next are at least
    # floor(horizon / minutes) - 1 apart, even with opposite rounding.
    minutes = 1440 * ((n + 539) // 540)
    gap = horizon // minutes - 1
    if gap < 1:
        return _sorted(horizon, events)
    shift = gap.bit_length() - 1
    size = 2 * ((horizon >> shift) + 1)
    if size > 16 * n:
        return _sorted(horizon, events)

    # Each bucket can intersect one source minute at most. Even slots
    # hold floor-rounded positive changes, odd slots the ceiling ones.
    bins = [None] * size
    for a, b, w in events:
        if w < 0:
            a, b, w = b, a, -w
        i = (a >> shift) << 1
        cell = bins[i]
        if cell is None:
            bins[i] = [a, w]
        elif cell[0] == a:
            cell[1] += w
        else:
            return _sorted(horizon, events)
        i = ((b >> shift) << 1) + 1
        cell = bins[i]
        if cell is None:
            bins[i] = [b, -w]
        elif cell[0] == b:
            cell[1] -= w
        else:
            return _sorted(horizon, events)

    result = _durations(horizon, filter(None, bins))
    if result is None:
        return _sorted(horizon, events)
    return result
