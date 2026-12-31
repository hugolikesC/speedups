"""Occupied and idle bay-minutes for a rolling delivery dispatch plan."""

from itertools import cycle


def _slot(vans, trucks, trailers, bays):
    starts = vans + trucks + trailers
    return (
        (0, 1, 0, 0, 0, trucks),
        (0, 0, 0, 0, 0, trailers),
        (1, 0, 1, 0, 0, vans),
        (15, 15, 0, 1, 0, 15 * starts),
        (-15, -15, 0, 0, 1, 15 * (bays - starts)),
    )


def generate(seed, ticks):
    """Return the opening reservations and a repeating two-hour dispatch plan."""
    # Each wave starts vans, box trucks and trailers in that order.
    waves = ((2, 2, 0), (2, 1, 0), (1, 2, 1), (2, 2, 0),
             (1, 1, 0), (1, 2, 1), (2, 1, 0), (1, 1, 1))
    bays = 10 + ((seed >> 16) & 3)
    plan = []
    for vans, trucks, trailers in waves:
        # Two independent choices per wave vary the scheduled route mix.
        vans += seed & 1
        if seed & 2:
            trucks = 3 - trucks
        seed >>= 2
        plan.append(_slot(vans, trucks, trailers, bays))
    # At opening, the last wave's trucks and penultimate wave's trailers
    # need one more slot. The last wave's trailers still need two.
    one = plan[-1][0][-1] + plan[-2][1][-1]
    two = plan[-1][1][-1]
    return (one, two, 0, 0, 0), tuple(plan), ticks


def direct(state, schedule, ticks):
    """Advance the two remaining-duration counts once per loading slot."""
    if not ticks:
        return state
    one, two, dispatched, busy, idle = state
    capacity = schedule[0][3][-1] + schedule[0][4][-1]
    waves = ((s[2][-1], s[0][-1], s[1][-1], s[3][-1]) for s in schedule)
    for _, (vans, trucks, trailers, start_minutes) in zip(range(ticks), cycle(waves)):
        occupied = 15 * (one + two) + start_minutes
        busy += occupied
        idle += capacity - occupied
        dispatched += one + vans
        one, two = two + trucks, trailers
    return one, two, dispatched, busy, idle
