"""Count a warehouse shuttle's rail changes over its next n stops.

Parallel rails circle the warehouse, with one stopping point per rail at
each bay. Routing instructions give the next stop ID from each point.
A leg goes straight or crosses to an adjacent rail. The starting point
sets the initial rail, so the first arrival can count as a change.
"""

from itertools import groupby
from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = rng.randint(2, 4)
    bay_count = rng.randint(8, 32)
    count = width * bay_count

    # Stop IDs come from the warehouse directory, independent of rail order.
    ids = list(range(count))
    rng.shuffle(ids)
    bays = [ids[i:i + width] for i in range(0, count, width)]
    next_stop = [0] * count
    rail = [0] * count
    for i, departures in enumerate(bays):
        arrivals = bays[(i + 1) % bay_count].copy()
        if rng.randrange(2):
            # A crossover swaps the destinations of two neighboring rails.
            j = rng.randrange(width - 1)
            arrivals[j], arrivals[j + 1] = arrivals[j + 1], arrivals[j]
        for track, stop in enumerate(departures):
            rail[stop] = track
            next_stop[stop] = arrivals[track]
    return n, rng.randrange(count), next_stop, rail


def total(n, initial, next_stop, rail):
    changes = 0
    stop = initial
    for _ in range(n):
        destination = next_stop[stop]
        if rail[destination] != rail[stop]:
            changes += 1
        stop = destination
    return changes


def check(n, initial, next_stop, rail):
    """Each run on one rail after the initial run starts with a change."""
    path = [initial]
    for _ in range(n):
        path.append(next_stop[path[-1]])
    runs = groupby(rail[stop] for stop in path)
    return sum(1 for _ in runs) - 1
