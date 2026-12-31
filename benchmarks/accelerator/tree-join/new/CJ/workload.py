"""Weekly seat availability across boat tour stages and optional shore visits."""

from itertools import islice
from math import isqrt
from random import Random


def _schedule(rng, fleet, routes):
    # Ten planned departures per boat per week. File corrections with the trip.
    slot = 0
    while True:
        week = 1 + slot // (10 * fleet)
        vessel = slot % fleet
        route = vessel % routes if rng.randrange(4) else rng.randrange(routes)
        yield 1, week, route, vessel
        if rng.randrange(16) == 0:
            yield -1, week, route, vessel
        slot += 1


def _stages(rng, routes, ports, limit):
    for route in range(routes):
        length = min(limit, rng.choice((2, 2, 3, 3, 3, 4, 5)))
        landings = tuple(rng.sample(range(1, ports), length - 1)) + (0,)
        for leg, port in enumerate(landings, 1):
            yield 1, leg, port, route


def _visits(rng, ports, limit):
    for port in range(ports):
        # Basic passage is always available. The home port ends the tour.
        yield 1, port, 0, 0
        if port:
            extras = min(limit - 1, rng.choice((0, 1, 1, 2)))
            for option in range(1, extras + 1):
                yield 1, port, option, rng.choice((20, 30, 45, 60))


def generate(seed, n):
    """Return the ledger, related catalogs, equality edges and weekly group."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 schedule records")
    rng = Random(seed)
    fleet = max(1, isqrt(n) // 2)
    routes = (2 * fleet + 2) // 3
    ports = min(n, 2 * routes + 1)

    stages = tuple(_stages(rng, routes, ports, min(ports, n // routes)))
    visits = tuple(_visits(rng, ports, n // ports))
    decks = tuple(
        (1, vessel, 2 * vessel + level, level)
        for vessel in range(fleet)
        for level in range(min(n // fleet, rng.choice((1, 1, 2))))
    )
    # Benches alternate between port and starboard in each row.
    benches = tuple(
        (rng.choice((1, 2, 2, 2)), i // 2, -1 if i % 2 == 0 else 1, deck)
        for _, _, deck, _ in decks
        for i in range(min(n // len(decks), rng.randint(6, 12)))
    )
    ledger = tuple(islice(_schedule(rng, fleet, routes), n))

    tables = ledger, stages, decks, visits, benches
    edges = ((0, 2, 3), (0, 3, 1), (1, 2, 1), (2, 2, 3))
    return tables, edges, 1
