"""Budget festival shuttle trips from the station to the venue, in cents.

The first train brings a booked group. Each later train brings a fixed
number of additional riders compared with the preceding one. Vans leave
after each arrival, so spare seats cannot serve a later group. Each van
carries 12 passengers. An empty group needs no trip, and a partly filled
van costs the full trip price.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_group = rng.randint(0, 72)
    growth = rng.randint(0, 12)
    trip_cents = 25 * rng.randint(100, 320)
    return n, first_group, growth, trip_cents


def total(n, first_group, growth, trip_cents):
    riders = first_group
    trips = 0
    for arrival in range(n):
        trips += (riders + 11) // 12
        riders += growth
    return trips * trip_cents


def check(n, first_group, growth, trip_cents):
    """Price full loads and the final partial load separately for each train."""
    cost = 0
    for arrival in range(n):
        full, leftover = divmod(first_group + arrival * growth, 12)
        cost += full * trip_cents
        if leftover:
            cost += trip_cents
    return cost
