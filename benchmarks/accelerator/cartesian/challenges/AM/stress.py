"""Distinguish repeated reads of one row from independent table positions."""


def _power(base, exponent):
    """Use only multiplication, sharing the equal halves of a square."""
    if exponent == 1:
        return base
    half = _power(base, exponent // 2)
    square = ("*", half, half)
    return ("*", base, square) if exponent % 2 else square


def cases():
    # Same two table positions in both cases. Move just the final power.
    signs = ((-2, 7, -9, 5), (2, 11, 0, 3))
    x, y = ("col", 0, 0), ("col", 1, 0)
    chain = x
    for _ in range(30):
        chain = ("*", chain, x)
    yield "same_row", (signs, signs), ("*", chain, _power(x, 33))
    yield "two_draws", (signs, signs), ("*", chain, _power(y, 33))

    # Both odd marginal sums vanish. The mixed product is negative.
    opposed = ((7, -1, -3, 3), (7, -1, 3, -3)) * 2 + ((0, 0, 0, 0),)
    a, b = ("col", 0, 2), ("col", 0, 3)
    yield "paired_columns", (opposed,), ("*", _power(("*", a, b), 15), ("*", b, b))

    # Eight binary choices before collecting repeated terms.
    samples = ((11, 0, 0, 0), (3, -2, 0, 0), (3, 2, 0, 0))
    p = _power(("col", 0, 1), 4)
    q = _power(("col", 1, 1), 4)
    yield "fourth_gap", (samples, samples), _power(("-", p, q), 8)

    # One power is reused with two partners. Another uses a different source.
    first = ((-1, 0, 0, 0), (2, 0, 0, 0))
    second = ((1, 0, 0, 0), (3, 0, 0, 0), (3, 0, 0, 0))
    third = ((5, 0, 0, 0), (-1, 0, 0, 0))
    z = ("col", 2, 0)
    px = _power(x, 17)
    shared = ("+", ("*", px, y), ("*", z, px))
    yield "mixed_roles", (first, second, third), ("-", shared, ("*", _power(y, 17), z))

    # A nonzero residue survives cancellation of opposite high powers.
    extremes = ((0, 0, 0, -1_000_000), (0, 0, 0, 2), (0, 0, 0, 1_000_000))
    offset = ((1, 0, 0, 0), (1, 0, 3, 0))
    delta = ("-", ("col", 1, 2), 1)
    raised = _power(("col", 0, 3), 61)
    yield "signed_residue", (extremes, offset), ("+", 1, ("*", raised, delta))

    # Matching row indices give zero. Both off-diagonal choices contribute.
    points = ((1, 2, 7, 5), (3, 4, 7, 5))
    forward = ("*", x, ("col", 1, 1))
    reverse = ("*", y, ("col", 0, 1))
    gap = ("-", ("*", forward, forward), ("*", reverse, reverse))
    yield "crossed_pairs", (points, points), _power(gap, 8)

    # All eight choices remain independent even when the tables are aliases.
    wide = tuple((0, 0, 0, v) for v in (0, 1, -1, 2))
    narrow = tuple((0, 0, 0, v) for v in (1, 2))
    base = ("col", 0, 3)
    for i in (2, 4, 6, 7, 5, 3, 1):
        base = ("*", base, ("col", i, 3))
    yield "eight_draws", (wide, narrow) * 4, _power(base, 8)
