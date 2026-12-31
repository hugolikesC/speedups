"""Expressions whose summands omit different tables of physical rows."""


def _column(values, field=0):
    return tuple((0,) * field + (v,) + (0,) * (3 - field) for v in values)


def cases():
    x = ("col", 0, 0)
    y = ("col", 1, 0)
    z = ("col", 2, 3)

    yield "unequal", (_column((2, 5)), _column((1, 3, 8))), ("+", x, y)

    # The constant uses neither factor. A third table is unused throughout.
    tables = (_column((2, -1)), _column((3,) * 4), _column((77, -11, 11)))
    yield "duplicates", tables, ("-", ("*", x, y), 7)

    # Expansion yields four different sets of referenced tables.
    middle = ((2, 5, 0, 0), (-1, 7, 0, 0), (3, -2, 0, 0))
    tables = (_column((1, 3)), middle, _column((-2, 0, 1, 3, 4), 3))
    yield "overlap", tables, ("*", ("+", x, y), ("-", ("col", 1, 1), z))

    # Cancelling the x terms still leaves seven choices for the first row.
    tables = (
        _column((1000000, -999999, 17, 4, 0, 5, 5)),
        _column((-3, 4)),
        _column((5, -2, 0, 3), 3),
    )
    yield "vanished", tables, ("-", ("*", ("+", x, y), z), ("*", x, z))

    # Only correctly scaled same-row products cancel.
    pairs = ((1, 10, 0, 0), (-2, 3, 0, 0))
    yield "balanced", (pairs, _column((1, 1, 2))), (
        "-", ("*", x, ("col", 0, 1)), ("*", y, y)
    )

    tables = (_column((2, 4, 6)), (), _column((5, 7), 3))
    yield "empty", tables, ("+", 11, ("+", ("*", x, z), y))

    square = ("*", x, x)
    tables = (_column((-1000000, 1000000)), _column((2, -7, 4)), _column((-2,), 3))
    yield "wide", tables, ("*", z, ("-", ("*", square, square), y))

    # Eight binomials give one term for every subset of the eight tables.
    values = ((1000000, -999997), (-1000000, 999998, -100, 101))
    tables = tuple(_column(values[i % 2], i % 4) for i in range(8))
    level = tuple(("+", 1, ("col", i, i % 4)) for i in range(8))
    while len(level) > 1:
        level = tuple(("*", level[i], level[i + 1]) for i in range(0, len(level), 2))
    yield "lattice", tables, level[0]
