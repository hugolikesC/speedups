"""Daily headcount changes against a visitor center's published roster."""

from collections import Counter
from itertools import accumulate, islice


def generate(seed, n, horizon):
    """Produce adjustment records in filing order. Day zero is a Monday."""
    if not (0 <= n <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("unsupported adjustment count or day range")

    mask = (1 << 64) - 1
    sequence = (0 if seed is None else seed) & mask

    def choose(width):
        nonlocal sequence
        sequence = (6364136223846793005 * sequence + 1442695040888963407) & mask
        return (sequence * width) >> 64

    adjustments = []
    days = max(1, horizon)

    def record(start, stop, change):
        if len(adjustments) < n and start < days:
            adjustments.append((min(start, horizon), min(stop, horizon), change))

    leave_lengths = (1, 1, 1, 2, 2, 3, 5, 7)
    while len(adjustments) < n:
        day = choose(days)
        monday = day - day % 7
        kind = choose(10)
        if kind < 6:
            if kind < 4:
                # Short individual absences can start any day.
                absent = 1
                length = leave_lengths[choose(len(leave_lengths))]
            else:
                # Groups leave for training early in the working week.
                day = monday
                absent = 2 + choose(4)
                length = 2 + choose(4)
            end = day + length
            record(day, end, -absent)
            if choose(4):
                # Relief starts on the same day or arrives partway through.
                delay = choose(min(3, length))
                cover = absent if choose(2) else 1 + choose(absent)
                record(day + delay, end, cover)
        elif kind < 9:
            # Weekend duties are exchanged for weekdays off. Either
            # side of the exchange may fall outside the reporting window.
            extra = 1 + choose(4)
            length = 1 + choose(2)
            saturday = monday + 5
            if saturday < days:
                record(saturday, saturday + length, extra)
                rest = monday + (7 if choose(2) else 2)
            else:
                rest = monday + choose(days - monday)
            record(rest, rest + length, -extra)
        else:
            # Extra staff for an exhibition, with a larger opening crew.
            end = day + 6 + choose(10)
            record(day, end, 2 + choose(5))
            record(day, day + 1 + choose(2), 1 + choose(4))

    return horizon, tuple(adjustments)


def direct(horizon, events):
    """Scan every day of a short roster with a dense difference array."""
    changes = [0] * (horizon + 1)
    for start, stop, change in events:
        changes[start] += change
        changes[stop] -= change
    daily = islice(accumulate(changes), horizon)
    return tuple(sorted(Counter(daily).items()))
