"""Deep products, powers of differences and nearby monomials."""


def _chain(base, copies, right=False):
    expr = base
    for _ in range(1, copies):
        expr = ("*", base, expr) if right else ("*", expr, base)
    return expr


def cases():
    m = 1_000_000
    x = ("col", 0, 0)
    y = ("col", 0, 1)
    z = ("col", 0, 2)

    # An even power preserves both signs and counts a repeated physical row.
    rows = ((-2, 0, 0, 0), (0, 0, 0, 0), (2, 0, 0, 0), (2, 0, 0, 0))
    yield "even", (rows,), _chain(x, 32)

    # Opposing large terms cancel. The remaining sign depends on the row.
    rows = ((m, 1, 0, 0), (-m, 1, 0, 0), (-3, 2, 0, 0), (3, -1, 0, 0))
    yield "odd", (rows,), ("*", y, _chain(x, 31, right=True))

    # All 64 factors land in the last field of the eighth table.
    last = ("col", 7, 3)
    unused = ((0, 0, 0, 0), (1, 2, 3, 4))
    rows = ((0, 0, 0, -m), (1, 0, 0, 0), (0, 1, 0, m - 1))
    tail = ("*", _chain(last, 16, right=True), _chain(last, 17))
    yield "maximum", (unused,) * 7 + (rows,), ("*", _chain(last, 31), tail)

    # Equal field numbers belong to different tables here.
    left = tuple((0, 1, v, 0) for v in (-2, -2, 2, 3))
    right = tuple((0, 2, v, 0) for v in (0, -1, -1, 1))
    other = ("col", 2, 2)
    expr = ("*", _chain(z, 31), _chain(other, 31, right=True))
    yield "independent", (left, ((0, 0, 0, 0),) * 3, right), expr

    # Each pair must be drawn from the same row before taking the power.
    rows = ((2, 3, 4, 0), (3, -2, -4, 0), (-2, 2, 1, 0), (0, m, 8, 0))
    yield "paired", (rows,), ("*", _chain(("*", x, y), 30), z)

    # Repeated squaring creates 256 additive terms before collection.
    rows = ((m, m - 1, 0, 0), (-m, 1 - m, 0, 0), (2, 0, 0, 0), (3, 3, 0, 0))
    difference = ("-", x, y)
    for _ in range(3):
        difference = ("*", difference, difference)
    yield "binomial", (rows,), ("*", difference, _chain(x, 31, right=True))

    # A folded constant still contributes once per physical row combination.
    rows = tuple((0, 0, v, 0) for v in (-1, 2, 3))
    yield "constant", (unused, rows), ("+", ("col", 1, 2), _chain(-m, 31))

    # Equal total degree with one occurrence shifted to the next field.
    rows = ((2, 1, 0, 0), (2, 2, 0, 0), (-2, -1, 0, 0), (-3, 2, 0, 0))
    a = ("*", _chain(x, 30), y)
    b = ("*", ("*", y, y), _chain(x, 29, right=True))
    yield "neighbors", (rows,), ("-", a, b)
