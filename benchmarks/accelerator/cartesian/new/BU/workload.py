"""Compare lateral load balance across bicycle courier shifts."""


from random import Random


def _shift(rng):
    half_width = rng.choice((55, 60, 65, 70, 75))
    offset = rng.choice((-5, 0, 0, 0, 5))
    minutes = rng.choice((10, 15, 20, 25, 30, 45, 60))
    # Allow ten minutes between deliveries for loading and paperwork.
    trips = rng.randint(180, 420) // (minutes + 10)
    return half_width + offset, half_width - offset, trips, minutes


def _packing(rng):
    depth = rng.choice((110, 140, 160, 190))
    shell = 300 + 3 * depth + rng.randrange(-50, 51, 10)
    # A bundle against the inner wall occupies part of the available depth.
    occupied = rng.randrange(0, depth + 1, 10)
    contents = occupied * rng.randint(12, 30)
    return shell, contents, depth // 2, occupied // 2


def _moment(side, rail):
    shell, contents, shell_offset, load_offset = (
        ("col", side, field) for field in range(4)
    )
    at_rail = ("*", ("+", shell, contents), ("col", 0, rail))
    beyond_rail = ("+", ("*", shell, shell_offset), ("*", contents, load_offset))
    return ("+", at_rail, beyond_rail)


def generate(seed, n):
    """Return independent choices of a shift, left packing and right packing."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    shifts = tuple(_shift(rng) for _ in range((n + 5) // 6))
    recipes = tuple(_packing(rng) for _ in range(n))
    # Two separate panniers can both follow the same packing recipe.
    tables = (shifts, recipes, recipes)
    signed = ("-", _moment(1, 0), _moment(2, 1))
    minutes = ("*", ("col", 0, 2), ("col", 0, 3))
    return tables, ("*", minutes, ("*", signed, signed))
