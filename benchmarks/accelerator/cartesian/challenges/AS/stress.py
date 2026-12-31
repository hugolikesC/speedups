"""Small formulas that distinguish table positions, columns and powers."""


def _col(table, field):
    return "col", table, field


def _multiply(factors):
    expr = factors[0]
    for factor in factors[1:]:
        expr = "*", expr, factor
    return expr


def _turn(row, offset):
    return row[-offset:] + row[:-offset]


def cases():
    a = ((1, 4, 9, 7), (3, -2, 2, -4))
    b = ((2, 5, 11, 23), (2, 5, 11, 23), (-1, 0, 17, 40))
    spare = ((0, 1, 2, 3), (2, 3, 4, 5), (-8, -9, -1, -3), (13, 14, 15, 16))
    x, y = _col(0, 0), _col(0, 1)
    z, w = _col(1, 0), _col(1, 1)
    original = ("*", ("-", x, z), ("+", y, ("*", 2, w)))
    yield "layout", (a, b, spare), original

    # Move both sources and their columns, then adjust every reference.
    moved_a = tuple((r[2], r[0], r[3], r[1]) for r in a)
    moved_b = tuple((r[1], r[3], r[0], r[2]) for r in b)
    twice = ("+", _col(2, 0), _col(2, 0))
    moved = ("*", ("+", twice, _col(1, 3)), ("-", _col(1, 1), _col(2, 2)))
    yield "renamed", (spare, moved_a, moved_b), moved

    # Change only which field of the first source fills each role.
    yield "fields", (a, b, spare), ("*", ("-", y, z), ("+", x, ("*", 2, w)))

    # Identical column marginals conceal opposite within-row correlations.
    aligned = ((-2, -1, 0, 1), (2, 1, 0, 1))
    crossed = ((-2, 1, 0, 1), (2, -1, 0, 1))
    swapped = ("*", ("-", z, x), ("+", w, ("*", 2, y)))
    yield "sources", (aligned, crossed), ("-", original, swapped)

    sequence = ((0, -5, 1, 2), (3, 1, 2, 3), (8, 6, 3, 1))
    u, v = _col(0, 2), _col(0, 3)
    powers = ("-", ("*", u, ("*", v, v)), ("*", ("*", u, u), v))
    yield "powers", (sequence,), powers

    # The same table object in two positions permits independent choices.
    same = ((1, 7, 2, -3), (4, 8, 0, 2), (4, 8, 0, 2))
    difference = ("-", _col(0, 3), _col(1, 3))
    yield "aliases", (same, same), ("*", difference, difference)

    # Both products use each source and column once, with reversed pairings.
    m = 1_000_000
    grid = (
        ((0, m, 11, m - 1), (5, m, -31, m - 1)),
        ((-m, 7, m, 2), (-m, 9, m, -3)),
        ((4, m, 5, m), (6, m, 0, m)),
        ((m, -7, -m, 2), (m, 3, -m, 5)),
    )
    forward = _multiply(tuple(_col(i, (i + 1) % 4) for i in range(4)))
    reverse = _multiply(tuple(_col((i + 1) % 4, i) for i in range(4)))
    yield "transpose", grid, ("-", forward, reverse)

    # A cyclic column rotation keeps each difference equal to i + 1.
    tables = tuple(
        tuple(
            _turn((j + i + 1, j, -14 + 2 * j, 100 - i * j), i % 4)
            for j in range(4 if i < 4 else 2)
        )
        for i in range(8)
    )
    terms = tuple(
        ("-", _col(i, i % 4), _col(i, (i + 1) % 4))
        for i in (7, 0, 5, 2, 6, 1, 3, 4)
    )
    yield "cycle", tables, _multiply(terms)
