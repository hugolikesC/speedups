"""Count simultaneous departures of two shuttle routes at a shared stop.

Each route has a first departure in minutes from the start of observation
and a fixed interval in minutes thereafter. Count each minute when both
leave, including minute zero and excluding the end of the observation.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    intervals = (5, 6, 8, 10, 12, 15, 20, 30)
    interval_a = rng.choice(intervals)
    interval_b = rng.choice(intervals)
    first_a = rng.randrange(interval_a)
    first_b = rng.randrange(interval_b)
    return n, first_a, interval_a, first_b, interval_b


def total(minutes, first_a, interval_a, first_b, interval_b):
    route_a = range(first_a, minutes, interval_a)
    route_b = range(first_b, minutes, interval_b)
    # Visit the shorter timetable and look up its departures in the other.
    if len(route_a) > len(route_b):
        route_a, route_b = route_b, route_a
    return sum(minute in route_b for minute in route_a)


def check(minutes, first_a, interval_a, first_b, interval_b):
    next_a = first_a
    next_b = first_b
    together = 0
    for minute in range(minutes):
        if next_a == next_b == minute:
            together += 1
        if next_a == minute:
            next_a += interval_a
        if next_b == minute:
            next_b += interval_b
    return together
