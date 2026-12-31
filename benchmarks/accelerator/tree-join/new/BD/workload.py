"""A regional ledger of generating capacity under time-of-use tariffs."""

from random import Random


def _tariffs(rng, n, plans):
    # Each plan has a standard rate and, when space permits, a daytime rate.
    rates = min(2, max(1, n // (3 * plans)))
    line_limit = min(3, n // (plans * rates))
    lines = []
    segments = []
    for plan in range(plans):
        base = plan * rates
        for offset in range(rates):
            card = base + offset
            # Base credit, optional network fee and optional incentive.
            lines.append((1 + offset, card, 0, plan))
            if line_limit >= 2 and rng.randrange(4):
                lines.append((-1, card, 1, plan))
            if line_limit >= 3 and rng.randrange(3) == 0:
                lines.append((1, card, 2, plan))

        # Four-hour blocks. Segments never cross a day tariff boundary.
        start = 0
        for stop, card in ((2, base), (5, base + rates - 1), (6, base)):
            limit = min(stop, n)
            while start < limit:
                duration = rng.randint(1, min(2, limit - start))
                segments.append((duration, plan, 4 * start, card))
                start += duration
    return tuple(segments), tuple(lines)


def generate(seed, n):
    """Build a fleet of n generators and its regional billing relationships."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 generators")
    rng = Random(seed)
    plans = max(1, min(24, n // 6))
    zone_count = max(1, n // 24)
    # Each region covers up to four zones. Column two identifies the operator.
    zones = tuple((1, zone // 4, rng.randrange(3), zone)
                  for zone in range(zone_count))
    stations = []
    generators = []
    while len(generators) < n:
        site = len(stations)
        technology = rng.randrange(4)
        available = 0 if rng.randrange(20) == 0 else 1
        stations.append((available, site, rng.randrange(zone_count), technology))
        # A station contracts one plan for all its generating units.
        plan = rng.randrange(plans)
        capacity = (1, 1, 1, 2) if technology < 2 else (1, 2, 2, 2)
        units = rng.choice((1, 1, 1, 2, 2, 3, 4, 6))
        for _ in range(min(units, n - len(generators))):
            generators.append((rng.choice(capacity), len(generators), site, plan))

    segments, lines = _tariffs(rng, n, plans)
    tables = (zones, tuple(stations), tuple(generators), segments, lines)
    edges = ((0, 3, 2), (1, 1, 2), (2, 3, 1), (3, 3, 1))
    return tables, edges, 1
