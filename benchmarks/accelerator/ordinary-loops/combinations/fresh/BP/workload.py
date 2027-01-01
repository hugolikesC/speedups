"""Count power system changes on an automated campus shuttle route.

Each move follows one link to the next station. Power type 1 means overhead
power and 0 means battery power. Entering a station with a different power
type counts as one change in either direction. The shuttle starts with the
correct system selected, so a trip with no moves has no changes.
"""

from itertools import groupby
from random import Random


def generate(seed, n):
    rng = Random(seed)

    # Each campus building has wired platforms. Some pairs of buildings
    # also have outdoor stops between them where the shuttle uses batteries.
    power_type = []
    for _ in range(rng.randint(3, 8)):
        power_type.extend([1] * rng.randint(1, 4))
        power_type.extend([0] * rng.randint(0, 3))

    stations = len(power_type)
    direction = rng.choice((-1, 1))
    next_station = [(i + direction) % stations for i in range(stations)]
    start = rng.randrange(stations)

    # A shuttle leaving the depot can serve a short spur before joining
    # the loop. Each extra stop leads to the previous starting point.
    for _ in range(rng.randint(0, 3)):
        next_station.append(start)
        power_type.append(0)
        start = len(next_station) - 1

    return n, start, next_station, power_type


def total(moves, start, next_station, power_type):
    station = start
    changes = 0
    for _ in range(moves):
        following = next_station[station]
        if power_type[station] != power_type[following]:
            changes += 1
        station = following
    return changes


def check(moves, start, next_station, power_type):
    """Each run of equal codes after the initial run begins with a switch."""
    route = [start]
    for _ in range(moves):
        route.append(next_station[route[-1]])
    systems = [power_type[stop] for stop in route]
    return sum(1 for _ in groupby(systems)) - 1
