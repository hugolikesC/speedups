"""Calculate a delivery truck's fuel bill in cents for n legs.

Each depot has a scheduled next destination and a fuel charge for that
outbound leg. Crossing a regional boundary adds a fixed surcharge, even
on a return trip. Reaching the starting depot again does not end the run.
A truck that travels zero legs pays nothing.
"""

from itertools import groupby
from random import Random


def generate(seed, n):
    rng = Random(seed)
    regions = []
    route = []
    for region in range(rng.randint(3, 8)):
        count = rng.randint(2, 7)
        depots = list(range(len(regions), len(regions) + count))
        regions.extend([region] * count)
        rng.shuffle(depots)
        route.extend(depots)

    # The truck can serve a few outlying depots before joining its circuit.
    destinations = [0] * len(route)
    for origin, destination in zip(route, route[1:]):
        destinations[origin] = destination
    destinations[route[-1]] = route[rng.randint(0, len(route) // 3)]

    fuel = [rng.randint(90, 1250) for _ in route]
    surcharge = rng.randint(2, 14) * 50
    return n, route[0], destinations, regions, fuel, surcharge


def total(n, start, destinations, regions, fuel, surcharge):
    bill = 0
    current = start
    for _ in range(n):
        destination = destinations[current]
        bill += fuel[current]
        if regions[current] != regions[destination]:
            bill += surcharge
        current = destination
    return bill


def check(n, start, destinations, regions, fuel, surcharge):
    """Every consecutive run of depots in one region after the first costs a fee."""
    stops = [start]
    for _ in range(n):
        stops.append(destinations[stops[-1]])
    charges = sum(fuel[depot] for depot in stops[:-1])
    runs = groupby(regions[depot] for depot in stops)
    crossings = sum(1 for _ in runs) - 1
    return charges + crossings * surcharge
