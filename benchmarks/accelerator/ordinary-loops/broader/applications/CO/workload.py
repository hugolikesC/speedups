"""Calculate the distance a campus shuttle drives over a given number of legs.

A shuttle can make a few initial pickups before joining a circular route.
Each stop has one next stop and a distance in metres to that stop. Count
every leg as it is driven, including later laps and any partial final lap.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pickups = rng.randint(0, 3)
    loop_stops = rng.randint(5, 18)
    order = list(range(pickups + loop_stops))
    rng.shuffle(order)

    # Stop numbers are independent of the order on the route.
    next_stop = [0] * len(order)
    for stop, destination in zip(order, order[1:] + [order[pickups]]):
        next_stop[stop] = destination
    leg_metres = [rng.randrange(150, 1501, 5) for _ in order]
    return n, order[0], next_stop, leg_metres


def total(legs, start, next_stop, leg_metres):
    distance = 0
    stop = start
    for _ in range(legs):
        distance += leg_metres[stop]
        stop = next_stop[stop]
    return distance


def check(legs, start, next_stop, leg_metres):
    # Trace just the first visits, then count whole and partial repeats.
    route = []
    stop = start
    while len(route) < legs and stop not in route:
        route.append(stop)
        stop = next_stop[stop]
    lengths = [leg_metres[s] for s in route]
    if len(route) == legs:
        return sum(lengths)
    lap = lengths[route.index(stop):]
    repeats, tail = divmod(legs - len(route), len(lap))
    return sum(lengths) + repeats * sum(lap) + sum(lap[:tail])
