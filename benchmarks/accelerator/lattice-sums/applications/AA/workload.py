"""Total shuttle waiting costs across equally likely passenger counts.

Scenario x adds x walk-up passengers to an existing booking. Compare the
number of boarding groups before and after accepting a small reservation.
Adding capacity minus one before floor division rounds each count up.

Everyone is waiting when the first group boards. Groups leave at fixed
intervals, filling all seats except possibly in the last group. The venue
values waiting time in cents per passenger-minute. If the reservation
requires another group, the venue pays a call-out fee and the last group
waits extra minutes for a standby shuttle. The sum in cents is the numerator
of the mean cost for a nonempty set of scenarios. This is a synthetic model.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    seats = rng.choice((8, 12, 14, 16, 20, 24, 28, 32))
    booked = rng.randint(1, 3 * seats)
    # Each cycle of 'seats' counts needs standby in exactly 'party' cases.
    # The first 1000 counts contain at least 31 full cycles with both outcomes.
    party = rng.randint(1, min(5, seats // 2))
    initial = booked + party
    after = (1, initial + seats - 1, seats)
    before = (1, booked + seats - 1, seats)

    cents_per_minute = rng.randint(8, 25)
    interval = cents_per_minute * rng.randint(5, 15)
    delay = cents_per_minute * rng.randint(4, 12)
    callout = 100 * rng.randint(20, 65)

    # P passengers in y groups wait (y-1)*P - seats*y*(y-1)/2
    # passenger-intervals. All capacities are even.
    half = seats * interval // 2
    base = interval * initial
    ordinary = (-base, -interval, base + half, 0, interval, -half, 0, 0, 0, 0)

    # Only P - seats*(y-1) passengers wait for the extra departure.
    standby = (callout + delay * (initial + seats) - base,
               delay - interval, base + half - delay * seats,
               0, interval, -half, 0, 0, 0, 0)
    return n, after, ">", before, standby, ordinary


def direct(n, left, rel, right, yes, no):
    """Count waits by the full departures preceding the final group."""
    _, after, seats = left
    before = right[1]
    initial = after - seats + 1
    interval = no[4]
    delay = yes[1] - no[1]
    callout = yes[0] - no[0] - delay * (initial + seats)

    cost = 0
    for x in range(n):
        groups = (after + x) // seats
        planned = (before + x) // seats
        full = groups - 1
        last = initial + x - seats * full
        waits = seats * full * (full - 1) // 2 + last * full
        cost += waits * interval
        if groups > planned:
            cost += callout + last * delay
    return cost
