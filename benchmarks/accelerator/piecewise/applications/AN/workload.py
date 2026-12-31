"""Energy in joules for a sequence of shrinking LED backdrop cues."""

from random import Random


def _size(value):
    # A large dimension needs at most three base-million digits.
    if value <= 1_000_000:
        return value
    high, low = divmod(value, 1_000_000)
    product = ("*", _size(high), 1_000_000)
    return ("+", product, low) if low else product


def generate(seed, n):
    rng = Random(seed)
    extra = rng.randint(2, 10)
    dim_rows = (n * rng.randint(2, 4) + 9) // 10
    bright = rng.randint(35, 90)
    dim = rng.randint(8, 24)
    controller = rng.randint(40, 85)

    height = ("-", _size(n), "x")
    area = ("*", height, ("+", height, extra))
    watts = ("if", "<=", 0, -1, n - dim_rows, dim, bright)

    # Two equal controllers split the original load. The second is
    # switched off when one can handle every remaining tile.
    initial = n * (n + extra)
    capacity = (initial + 1) // 2
    drive = ("if", ">", 1, -(2 * n + extra), initial - capacity,
             2 * controller, controller)
    return n, ("+", ("*", area, watts), drive)


def direct(n, expr):
    _, lighting, drive = expr
    _, area, watts = lighting
    extra = area[2][2]
    # The quadratic's linear coefficient is minus the sum of starting sides.
    height = (-drive[3] - extra) // 2
    capacity = height * (height + extra) - drive[4]
    dim_rows = height - watts[4]
    dim, bright = watts[5], watts[6]
    dual, single = drive[5], drive[6]
    joules = 0
    for rows in range(height, height - n, -1):
        tiles = rows * (rows + extra)
        joules += tiles * (dim if rows <= dim_rows else bright)
        joules += dual if tiles > capacity else single
    return joules
