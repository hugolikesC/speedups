"""Small exact products with shifted factors and widely separated magnitudes."""


def _column(*values):
    return tuple((v, 0, 0, 0) for v in values)


def cases():
    m = 1_000_000
    x = ("col", 0, 0)
    y = ("col", 0, 1)
    z = ("col", 1, 0)

    center = m - 1
    symmetric = ("*", ("-", x, center), ("+", x, center))
    yield "symmetric", (_column(m - 2, center, m),), symmetric

    # All three copies of the unused row multiply the result.
    tables = _column(m - 1, m, m - 1), _column(-m, 3 - m, 1 - m, 1 - m), _column(0, 0, 0)
    yield "unused", tables, ("*", ("-", m, x), ("+", z, m))

    paired = ((m - 2, 2 - m, 0, 0), (center, -center, 0, 0), (m, -m, 0, 0))
    yield "correlated", (paired,), ("*", ("+", x, -center), ("-", y, -center))

    # Both columns sum to zero before the shifts.
    tables = _column(m, -m), _column(-1, 0, 1)
    yield "centered", tables, ("*", ("+", 1, x), ("+", ("-", 0, m), z))

    # Place a unit contribution between the two large opposing powers.
    offset = ("-", x, 1)
    square = ("*", offset, offset)
    fifth = ("*", square, ("*", offset, square))
    yield "fifth", (_column(m, 2, 2 - m),), fifth

    tables = _column(m - 2, center, m), _column(m, -m, 0, 1)
    first = ("-", ("+", x, z), center)
    second = ("-", x, ("+", z, center))
    yield "coupled", tables, ("*", first, second)

    # Alternate tables of four and two rows. Each factor uses a different source.
    def source(i):
        values = (-m, 3 - m) if i % 2 else (m, m - 1, m - 1, m - 2)
        return tuple(tuple(v if k == i % 4 else k for k in range(4)) for v in values)

    tables = tuple(source(i) for i in range(8))
    expr = ("-", m, x)
    for i in range(1, 8):
        col = ("col", i, i % 4)
        factor = ("+", m, col) if i % 2 else ("-", m, col)
        expr = ("*", expr, factor)
    yield "grid", tables, expr

    # Six initial y factors followed by 28 pairs reach degree 62 in y.
    pair = ("*", y, y)
    expr = ("*", ("*", ("-", x, m), pair), ("*", pair, pair))
    for _ in range(28):
        expr = ("*", expr, pair)
    rows = ((m, m, 0, 0), (m - 1, -m, 0, 0), (m - 2, 1, 0, 0))
    yield "scale", (rows,), expr
