"""Morning trains on local loops with transfers within separate regions."""

from math import isqrt
from random import Random


def _connect_region(stops, graph, rng):
    hubs = []
    start = 0
    while start < len(stops):
        end = start + rng.randrange(5, 13)
        if len(stops) - end < 3:
            end = len(stops)
        loop = stops[start:end]
        start = end
        size = len(loop)

        if size > 1:
            for i, station in enumerate(loop):
                depart = graph[station]
                forward = loop[(i + 1) % size]
                depart.append(forward)
                if size > 2:
                    depart.append(loop[i - 1])
                if size >= 5 and rng.randrange(5) == 0:
                    depart.append(loop[(i + 2) % size])
                if rng.randrange(12) == 0:
                    depart.append(forward)  # A parallel local departure.

        # Inbound transfer trains always run. Some have a return service.
        hub = loop[0]
        if hubs:
            parent = rng.choice(hubs)
            graph[hub].append(parent)
            if rng.randrange(3) == 0:
                graph[parent].append(hub)
        hubs.append(hub)


def generate(seed, n, q):
    """Return directed adjacency tuples and ordered station pairs."""
    if n < 1 or q < 0:
        raise ValueError("Require at least one station and nonnegative query count")
    rng = Random(seed)
    stations = list(range(n))
    rng.shuffle(stations)
    count = 1 if n < 6 else max(2, isqrt(n) // 3)
    regions = [stations[i * n // count:(i + 1) * n // count] for i in range(count)]
    # At most four local edges per station and two transfers per loop.
    graph = [[] for _ in stations]
    for stops in regions:
        _connect_region(stops, graph, rng)
    for departures in graph:
        rng.shuffle(departures)

    requests = []
    for _ in range(q):
        stops = rng.choice(regions)
        origin = rng.choice(stops)
        kind = rng.randrange(8)
        if kind < 3:
            destination = stops[0]
        elif kind == 3:
            origin, destination = stops[0], origin
        elif kind < 7:
            destination = rng.choice(stops)
        else:
            destination = rng.randrange(n)
        requests.append((origin, destination))
    return tuple(map(tuple, graph)), tuple(requests)
