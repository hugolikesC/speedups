"""Park crossing observations, route alternatives and local weather reports."""

from math import isqrt
from random import Random


# Clear, drizzle, heavy rain and fog. Each tuple samples a signed flow score.
_SKIES = (0, 0, 0, 1, 1, 2, 3)
_FLOW = (
    (-2, -1, -1, 0, 1, 1, 2, 2),
    (-2, -1, 0, 0, 1, 1, 2),
    (-1, 0, 0, 0, 1),
    (-1, 0, 0, 1),
)


def _weather(rng, periods):
    sky = rng.choice(_SKIES)
    for _ in range(periods):
        if rng.randrange(6) == 0:
            sky = rng.choice(_SKIES)
        yield sky


def _reports(rng, skies, limit):
    for period, sky in enumerate(skies):
        for gauge in range(rng.randint(1, limit)):
            local = rng.choice(_SKIES) if rng.randrange(5) == 0 else sky
            yield (1 if local == sky else 0), gauge, local, period


def generate(seed, n):
    """Return five tables, their equality edges and the weather group column."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 observations")
    rng = Random(seed)
    sites = isqrt(n)
    periods = (n + sites - 1) // sites
    skies = tuple(_weather(rng, periods))

    # A monitoring round visits every counter except in a partial last round.
    observations = tuple(
        (rng.choice(_FLOW[sky]), site, t, sky)
        for t, sky in enumerate(skies)
        for site in range(min(sites, n - t * sites))
    )

    # Several marked routes can share a counter on the park loop.
    routes = tuple(
        (1 if shift == 0 else rng.choice((-1, 1)), (site + shift) % sites, site, shift)
        for site in range(sites)
        for shift in (0, 1, -1)[:min(sites, rng.choice((1, 1, 2, 2, 3)))]
    )

    # Negative IDs distinguish outgoing spurs from the approach routes.
    turns = tuple(
        (0 if rng.randrange(12) == 0 else 1, -1 - ((route + shift) % sites), shift, route)
        for route in range(sites)
        for shift in (0, 1, -1, 2)[:min(sites, rng.choice((1, 2, 2, 3, 4)))]
    )
    markers = tuple(
        (rng.choice((1, 1, 2)), 3 * spur + position, -1 - spur, position)
        for spur in range(sites)
        for position in range(rng.randint(1, min(3, sites)))
    )
    reports = tuple(_reports(rng, skies, min(3, n // periods)))

    tables = observations, routes, turns, markers, reports
    edges = ((0, 1, 2), (1, 1, 3), (2, 1, 2), (0, 2, 3))
    return tables, edges, 3
