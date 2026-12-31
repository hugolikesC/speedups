"""Concurrent photobooth commitments in a rental company's booking ledger."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    """Create exactly n booking lines, including changes to existing hires."""
    modulus = 1 << 64
    state = seed % modulus

    def choose(size):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) % modulus
        return (state * size) >> 64

    # One day runs from 08:00 to 08:00 in quarter-hour slots.
    days = max(1, (horizon + 95) // 96)
    lengths = (8, 12, 12, 16, 16, 16, 20, 24)
    quantities = (1, 1, 1, 1, 1, 1, 2, 2, 3, 4)
    events = []
    while len(events) < n:
        day = choose(days)
        weekday = day % 7
        if weekday < 4 and choose(5) < 3:
            weekend = day - weekday + 4 + choose(2)
            if weekend < days:
                day = weekend

        # Evening parties and daytime functions book half-hour starts.
        base = day * 96
        available = min(96, horizon - base)
        evening = choose(10) < (8 if day % 7 in (4, 5) else 4)
        slot = 32 + 2 * choose(9) if evening else 4 + 2 * choose(11)
        if slot >= available:
            slot = choose(available) if available else 0
        start = base + slot
        stop = min(horizon, start + lengths[choose(len(lengths))])
        units = quantities[choose(len(quantities))]
        events.append((start, stop, units))
        if len(events) == n or start == stop:
            continue

        change = choose(20)
        if change < 4:
            # An extra booth handles the arrival rush.
            events.append((start, min(stop, start + 4 + 2*choose(3)), 1))
        elif change < 7 and stop < horizon:
            # One booth stays on after the package ends.
            events.append((stop, min(horizon, stop + 4 + 4*choose(2)), 1))
        elif change < 9 and stop - start > 1:
            # An early pack-up releases part or all of this booking.
            release = start + 1 + choose(stop - start - 1)
            events.append((release, stop, -1 - choose(units)))
        elif change == 9:
            events.append((start, stop, -units))

    return horizon, tuple(events)


def direct(horizon, events):
    """Count slots at each fleet size over a small planning window."""
    delta = [0] * (horizon + 1)
    for start, stop, units in events:
        delta[start] += units
        delta[stop] -= units
    delta.pop()
    return tuple(sorted(Counter(accumulate(delta)).items()))
