"""Compare two repeating train departure timetables on a common time axis."""

from itertools import cycle, islice
from random import Random


def generate(seed, ticks):
    """Build a timetable revision that restores equal gaps between departures."""
    bits = Random(seed).getrandbits
    spacing = 60 * (6 + bits(2))
    origin = 3600 * (5 + bits(1))
    adjustment = 5 * (bits(2) - 2)

    # The old plan pairs a long gap with a short one. Offsets are relative
    # to the evenly spaced reference, including the train before the pattern.
    offsets = []
    for _ in range(2 + bits(2)):
        offsets.append(15 + 5 * bits(3))
        offsets.append(-15 - 5 * bits(3))
    previous = offsets[-1]
    state = (origin + previous, origin + adjustment, 0, 0)
    steps = []
    for offset in offsets:
        gap = spacing + offset - previous
        passengers = 75 + bits(7) + (80 if gap > spacing else 0)
        change = spacing - gap
        steps.append(((1, 0, 0, 0, gap),
                      (0, 1, 0, 0, spacing),
                      (-1, 1, 1, 0, change),
                      (-passengers, passengers, 0, 1, passengers * change)))
        previous = offset
    return state, tuple(steps), ticks


def direct(state, schedule, ticks):
    """Walk train pairs in order and accumulate their signed departure shifts."""
    if not ticks:
        return state
    old, revised, shift_sum, passenger_sum = state
    plan = tuple((step[0][-1], step[1][-1], step[3][1]) for step in schedule)
    for gap, spacing, passengers in islice(cycle(plan), ticks):
        old += gap
        revised += spacing
        shift = revised - old
        shift_sum += shift
        passenger_sum += passengers * shift
    return old, revised, shift_sum, passenger_sum
