"""A parcel network's weekly squared-distance baseline for collection points."""

from random import Random


def generate(seed, n):
    """Return neighborhood parcels, counter slots and their weekly distance score."""
    if not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 neighborhood blocks")
    rng = Random(seed)

    # A city center with residential districts along a corridor or on four sides.
    radius = rng.randint(3000, 15000)
    districts = ((-radius, 0), (radius, 0))
    if rng.randrange(2):
        districts += ((0, radius), (0, -radius))

    def point(counter):
        business = rng.randrange(5) < 2
        x, y = (0, 0) if business else rng.choice(districts)
        spread = radius // (6 if business else 4)
        x += rng.randint(-spread, spread) + rng.randint(-spread, spread)
        y += rng.randint(-spread, spread) + rng.randint(-spread, spread)

        weekday = rng.randint(90, 360) if counter else rng.randint(4, 50)
        if business:
            weekend = 0 if counter and rng.randrange(2) else weekday // 4
        else:
            weekend = weekday * rng.randint(10, 15) // 10
        return x, y, weekday, weekend

    blocks = tuple(point(False) for _ in range(n))
    counters = tuple(point(True) for _ in range((n + 7) // 8))
    dx = ("-", ("col", 0, 0), ("col", 1, 0))
    dy = ("-", ("col", 0, 1), ("col", 1, 1))
    squared = ("+", ("*", dx, dx), ("*", dy, dy))
    workday = ("*", ("col", 0, 2), ("col", 1, 2))
    weekend = ("*", ("col", 0, 3), ("col", 1, 3))
    pairings = ("+", ("*", 5, workday), ("*", 2, weekend))
    return (blocks, counters), ("*", squared, pairings)
