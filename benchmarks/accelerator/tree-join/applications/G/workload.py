"""Crowding and spare-parts exposure for a synthetic bus timetable."""

from math import isqrt
from random import Random


def _service(rng, n, families):
    windows = max(1, n // rng.randint(6, 10))
    per_route = rng.randint(3, 6)
    routes = (windows + per_route - 1) // per_route
    regular = tuple(rng.randrange(families) for _ in range(routes))
    choices = []
    observations = []
    for window in range(windows):
        route = window // per_route
        peak = rng.randrange(3) == 0
        # Peak windows get double the scheduling weight.
        choices.extend(((route, window, peak),) * (2 if peak else 1))
        stops = rng.sample(range(12), rng.randint(1, min(5, n)))
        for stop in stops:
            load = rng.randint(70, 130) if peak else rng.randint(20, 100)
            crowd = 2 if load >= 95 else 1 if load >= 65 else 0
            observations.append((crowd, window, 12 * route + stop, load))

    departures = []
    for _ in range(n):
        route, window, peak = rng.choice(choices)
        buses = 2 if peak and rng.randrange(6) == 0 else 1
        family = regular[route] if rng.randrange(8) else rng.randrange(families)
        departures.append((buses, route, window, family))
    return tuple(departures), tuple(observations)


def _inventory(rng, n, families):
    catalog = min(3 * families, max(1, n // 4))
    limit = min(6, catalog, n // families)
    fitments = []
    for family in range(families):
        size = rng.randint(min(2, limit), limit)
        for part in rng.sample(range(catalog), size):
            criticality = rng.randint(1, 2)
            interval_days = rng.choice((30, 60, 90, 180))
            fitments.append((criticality, part, family, interval_days))

    stock = []
    for part in range(catalog):
        for store in rng.sample(range(8), rng.randint(1, min(n, 4))):
            pressure = rng.choice((-2, -1, 0, 0, 1, 2))
            lead_days = rng.randint(1, 14)
            stock.append((pressure, store, lead_days, part))
    return tuple(fitments), tuple(stock)


def generate(seed, n):
    """Return four tables, their equality joins and the route column."""
    if type(n) is not int:
        raise TypeError("n must be an integer")
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    rng = Random(seed)
    families = max(1, isqrt(n) // 2)
    departures, observations = _service(rng, n, families)
    fitments, stock = _inventory(rng, n, families)
    tables = departures, observations, fitments, stock
    edges = ((0, 2, 1), (0, 3, 2), (2, 1, 3))
    return tables, edges, 1
