"""Eight bounded join chains with threshold changes at multiple levels."""


def _col(table, field):
    return "col", table, field


def _keys(field, *values):
    return tuple((0,) * field + (x,) + (0,) * (3 - field) for x in values)


def cases():
    # Two root rows with the same label can have different reachability.
    tables = (
        ((2, 0, 4, 0), (0, 0, -6, 0), (3, 0, -6, 0),
         (1, 0, 4, 0), (0, 0, -6, 0), (4, 0, 88, 0)),
        _keys(1, 2, 0, 1, 1),
        _keys(3, 1, 3, 2, 2),
        _keys(2, 2, 3, 1),
    )
    edges = ((0, 0, "<=", 1), (1, 1, "<", 3), (2, 3, "<=", 2))
    yield "stairs", tables, edges, 2, -3

    # The two incoming zeroes have different outgoing thresholds.
    tables = (
        ((-2, 0, 0, 2), (4, 0, 0, 0), (7, 0, 0, -1), (4, 0, 0, 1)),
        ((0, 0, 4, 0), (0, 0, 1, 0), (2, 0, 3, 0), (1, 0, 0, 0)),
        ((0, 2, 0, 1), (0, 1, 0, 2), (0, 0, 0, 3), (0, 2, 0, 4)),
        ((6, 1, 0, 0), (-2, 0, 0, 0), (-4, 2, 0, 0), (3, 1, 0, 0)),
    )
    edges = ((0, 3, ">=", 0), (1, 2, "<", 3), (2, 1, ">=", 1))
    yield "pivot", tables, edges, 0, _col(3, 0)

    # A value participates in both adjacent comparisons and a square.
    tables = (
        ((0, 2, 8, 0), (1, -1, -5, 0), (2, 1, 99, 0)),
        ((3, 1, 0, 0), (-2, 2, 0, 0)),
        _keys(3, 2, 1),
        _keys(2, 0, 1),
        ((0, 0, 0, 6), (1, 0, 0, -2), (1, 0, 0, 4)),
    )
    edges = ((0, 0, "<", 1), (1, 1, ">=", 3), (2, 3, ">", 2), (3, 2, "<=", 0))
    z = _col(2, 3)
    left = ("+", _col(0, 1), ("*", _col(1, 0), z))
    right = ("-", _col(4, 3), _col(3, 2))
    yield "zigzag", tables, edges, 2, ("+", ("*", left, right), ("*", z, z))

    # Every proper contiguous subchain has a witness. The whole chain has none.
    tables = (
        _keys(0, 0, 0), _keys(1, 0, 1, -1, 2), _keys(2, 1, 3, 2),
        _keys(3, 3, 2, 1), _keys(0, 5, 2, 4, 3), _keys(1, 4, 4),
    )
    edges = ((0, 0, "<", 1), (1, 1, "<", 2), (2, 2, "<", 3),
             (3, 3, "<", 0), (4, 0, "<", 1))
    yield "deadend", tables, edges, 0, 1

    # Strict and inclusive endpoints with totals outside signed 64 bits.
    m = 1_000_000
    tables = (
        ((m, m, 0, -4), (-m, m, 0, 7), (0, -m, 0, 2)),
        _keys(1, m, 0, -m), _keys(2, 0, -m, m), _keys(3, 0, -m, -m),
    )
    edges = ((0, 0, ">=", 1), (1, 1, ">", 2), (2, 2, ">=", 3))
    gap = ("-", _col(1, 1), _col(2, 2))
    scale = ("*", _col(0, 1), _col(3, 3))
    yield "bounds", tables, edges, 3, ("*", scale, ("*", gap, gap))

    # Each leaf subtotal vanishes. One root still has positive earnings.
    tables = (
        ((0, -2, 0, 0), (1, 3, 0, 0)),
        ((2, 0, 0, 0), (-3, 0, 1, 0)),
        _keys(0, 1, 0),
        ((0, 7, 0, 0), (-1, 8, 0, 0), (0, -7, 0, 0), (-1, -8, 0, 0)),
    )
    edges = ((0, 0, ">=", 2), (1, 2, "<=", 0), (2, 0, ">", 0))
    yield "balance", tables, edges, 1, ("+", _col(1, 0), _col(3, 1))

    # One excluded key removes all suffixes of both tied rows.
    tables = (
        _keys(2, 1, 0, -2, -1), _keys(0, 0, 1, -1),
        _keys(1, 1, 0, 1, -1), _keys(3, 0, 1, 2),
    )
    edges = ((0, 2, "<", 0), (1, 0, "!=", 1), (2, 1, "<=", 3))
    first = ("-", _col(1, 0), _col(0, 2))
    last = ("-", _col(3, 3), _col(2, 1))
    yield "holes", tables, edges, 2, ("*", first, last)

    # Alternating weak comparisons with 64 distributed terms and 4096 selections.
    bits = ((0, -1, 1, 0), (1, 1, 2, 0))
    tables = (bits * 2,) * 4 + (bits,) * 4
    edges = tuple((i, 0, "<=" if i % 2 == 0 else ">=", 0) for i in range(7))
    expr = ("*", _col(0, 1), _col(7, 2))
    for i in range(1, 7):
        expr = ("*", expr, ("+", 1, _col(i, 0)))
    yield "ladder", tables, edges, 1, expr
