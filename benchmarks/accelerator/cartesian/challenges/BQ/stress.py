"""Small exact sums with large signed powers and low-order residuals."""


def _power(base, exponent):
    """Write a power using only multiplications in the expression tree."""
    if exponent == 1:
        return base
    half = _power(base, exponent // 2)
    square = ("*", half, half)
    return ("*", square, base) if exponent % 2 else square


def _column(k, values):
    return tuple((0,) * k + (value,) + (0,) * (3 - k) for value in values)


def cases():
    m = 1_000_000
    x, y, z, w = (("col", 0, k) for k in range(4))

    # A unit arrives between opposite 379-digit contributions.
    yield "odd_gap", (_column(0, (m, 1, -m)),), _power(x, 63)

    # The same large even powers occur on different physical rows.
    a = 999_983
    rows = ((-a, 2, 0, 0), (-2, 1, 0, 0), (0, a, 0, 0))
    yield "even_swap", (rows,), ("-", _power(x, 32), _power(y, 32))

    # Consecutive integers give x*x - (x-1)*(x+1) = 1.
    rows = (
        (m - 1, m - 2, m, 0),
        (1 - m, -m, 2 - m, 0),
        (a, a, a, 0),
        (0, 1, 1, 0),
    )
    determinant = ("-", ("*", x, x), ("*", y, z))
    yield "unit_determinant", (rows,), _power(determinant, 8)

    # All four factors must use fields from one row.
    rows = ((m, m - 3, -a, a - 4), (-1, 1, 1, 1), (-m, m - 3, -a, a - 4))
    left = ("*", _power(x, 17), _power(y, 15))
    right = ("*", _power(z, 16), _power(w, 16))
    yield "mixed_powers", (rows,), ("*", left, right)

    # A long left-associated product and a balanced one have different
    # multiplicities. The unused third table repeats the whole difference.
    deep = y
    for _ in range(30):
        deep = ("*", deep, y)
    tables = (
        _column(1, (-m, -1)),
        _column(3, (-m, 0, -m, 0)),
        ((7, 8, 9, 10),) * 3,
    )
    yield "unequal_masses", tables, ("-", deep, _power(("col", 1, 3), 31))

    # Small signed sums in eight independent sources, using all field offsets.
    tables = ()
    expr = None
    for i, remainder in enumerate((1, -1, 1, 1, -1, 1, 1, -1)):
        big = m - 137 * i
        values = (0, remainder) if i in (4, 5) else (big, remainder, -big)
        tables += (_column(i % 4, values),)
        factor = _power(("col", i, i % 4), 29 if i in (0, 7) else 1)
        expr = factor if expr is None else ("*", expr, factor)
    yield "eight_sources", tables, expr

    # Folding the signed literals must preserve the nested subtraction.
    offset = ("-", ("*", _power(-m, 31), z), 1)
    yield "literal_offset", (_column(2, (-2, -1, 0)),), ("-", _power(m, 31), offset)

    # The high digits must survive too, even when the low digits look right.
    yield "high_low", (_column(3, (-1, -m)),), _power(w, 64)
