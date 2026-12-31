"""Moving time by elevation band for selected stretches of a bicycle route."""

from random import Random


def _route(rng, n):
    # Twenty metres at a grade of one per mille adds twenty millimetres.
    base = rng.randrange(25, 2101)
    limit = rng.randrange(15, 91)
    floor = max(-40, base - 10 * limit) * 1000
    ceiling = (base + 10 * limit) * 1000
    height = base * 1000
    cruise = rng.randrange(210, 331)  # tenths of a kilometre per hour
    speed = cruise
    remaining = n
    while remaining:
        stretch = rng.randrange(8, 121)
        distance = 20 * stretch
        down = min(limit, (height - floor) // distance)
        up = min(limit, (ceiling - height) // distance)
        grade = rng.randrange(-down, up + 1)
        target = max(55, cruise - 2 * grade + rng.randrange(-15, 16))
        take = min(stretch, remaining)
        for _ in range(take):
            speed = (3 * speed + target + 2) // 4
            milliseconds = (720_000 + speed // 2) // speed
            yield height // 1000, milliseconds
            height += 20 * grade
        remaining -= take


def _charts(rng, rows, q):
    n = len(rows)
    for first in range(0, q, 5):
        # Select a climb, a longer split, a stage or the route overview.
        view = rng.randrange(10)
        if view < 4:
            span, step = min(n, rng.randrange(25, 201)), 10
        elif view < 7:
            span, step = min(n, rng.randrange(201, 1001)), 25
        elif view < 9:
            span, step = min(n, rng.randrange(1001, 6001)), 50
        else:
            span, step = n, 100
        left = rng.randrange(n - span + 1)
        right = left + span
        selected = rows[rng.randrange(left, right)][0]
        bottom = (selected // step - 2) * step
        for band in range(min(5, q - first)):
            low = bottom + band * step
            yield left, right, low, low + step


def generate(seed, n, q):
    """Return the route records and the requested chart bins in display order."""
    if type(n) is not int or type(q) is not int or n < 1 or q < 0:
        raise ValueError("Expected a positive integer n and a nonnegative integer q")
    rng = Random(seed)
    rows = tuple(_route(rng, n))
    return rows, tuple(_charts(rng, rows, q))
