"""Energy across stage lighting presets and alternative fixture packages."""

from random import Random


def _looks(rng, count):
    # Front, side, back and spot levels vary together by scene.
    scenes = (
        (0, 0, 0, 0),
        (80, 35, 25, 0),
        (70, 30, 20, 85),
        (20, 80, 75, 0),
        (0, 15, 60, 90),
        (95, 85, 90, 75),
    )
    rows = []
    for _ in range(count):
        scene = rng.choice(scenes)
        rows.append(tuple(min(100, x + rng.randint(-10, 10)) if x else 0 for x in scene))
    return tuple(rows)


def _packages(rng, count, ratings, load):
    rows = []
    for _ in range(count):
        rated = rng.choice(ratings)
        # Higher output fixtures can cover a bank in fewer pairs.
        target = rng.randint(3 * load // 4, 5 * load // 4)
        fixtures = 2 * ((target + 2 * rated - 1) // (2 * rated))
        idle = rng.randint(3, 10)
        span = rated - idle
        bend = span // 4
        quadratic = rng.randint(-bend, bend)
        linear = span - quadratic
        rows.append((fixtures, idle, linear, quadratic))
    return tuple(rows)


def _bank(k):
    a, b = ("col", 0, k), ("col", 1, k)
    count, idle, linear, curve = (("col", k + 2, j) for j in range(4))
    # 30,000 times mean watts for a linear fade between two percentages.
    base = ("*", 30_000, idle)
    slope = ("*", ("*", 150, linear), ("+", a, b))
    squares = ("+", ("+", ("*", a, a), ("*", a, b)), ("*", b, b))
    return ("*", count, ("+", ("+", base, slope), ("*", curve, squares)))


def generate(seed, n):
    """Return a three-second transition study with energy in microjoules."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer between 1 and 8192")
    rng = Random(seed)
    tables = (
        _looks(rng, n),
        _looks(rng, (n + 1) // 2),
        _packages(rng, (n + 11) // 12, (120, 180, 240, 300), 2400),
        _packages(rng, (n + 15) // 16, (60, 90, 120, 150), 900),
        _packages(rng, (n + 23) // 24, (100, 150, 200, 250), 1600),
        _packages(rng, (n + 31) // 32, (180, 240, 300, 360), 800),
    )
    banks = ("+", ("+", _bank(0), _bank(1)), ("+", _bank(2), _bank(3)))
    return tables, ("*", 100, banks)
