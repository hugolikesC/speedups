"""Calculate zone surcharges in cents for a festival equipment van.

The van makes one round of supplier pickups, then circulates among stages.
The quote starts at a pickup or at the first stage and covers n legs. Each
leg between different service zones incurs the same fee, including the leg
back to the first stage. An empty trip or a trip within one zone costs zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    fee = 25 * rng.randint(3, 18)
    zone_count = rng.randint(2, 6)

    # Nearby suppliers and stages are served in groups.
    route = []
    for _ in range(rng.randint(1, 5)):
        route.extend([rng.randrange(zone_count)] * rng.randint(1, 4))
    first_stage = len(route)
    for _ in range(rng.randint(2, 9)):
        route.extend([rng.randrange(zone_count)] * rng.randint(1, 5))

    # Stop numbers are independent of the visit order.
    stops = list(range(len(route)))
    rng.shuffle(stops)
    links = [0] * len(stops)
    zones = [0] * len(stops)
    for stop, zone in zip(stops, route):
        zones[stop] = zone
    for origin, destination in zip(stops, stops[1:]):
        links[origin] = destination
    links[stops[-1]] = stops[first_stage]
    start = stops[rng.randrange(first_stage + 1)]
    return n, start, links, zones, fee


def total(n, start, links, zones, fee):
    charge = 0
    state = start
    for step in range(n):
        destination = links[state]
        if zones[destination] != zones[state]:
            charge += fee
        state = destination
    return charge


def check(n, start, links, zones, fee):
    """Count crossings in the pickup route, complete circuits and final legs."""
    positions = {}
    labels = []
    stop = start
    while stop not in positions:
        positions[stop] = len(labels)
        labels.append(zones[stop])
        stop = links[stop]
    entry = positions[stop]
    labels.append(zones[stop])  # Include the closing leg of the circuit.
    crossings = [a != b for a, b in zip(labels, labels[1:])]
    if n <= entry:
        return fee * sum(crossings[:n])
    laps, extra = divmod(n - entry, len(crossings) - entry)
    return fee * (laps * sum(crossings[entry:]) + sum(crossings[:entry + extra]))
