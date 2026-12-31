"""An unrestricted edge removes its comparison, not the child's data."""


def cases():
    # Swapping one column preserves both marginal distributions.
    roots = ((5, 2, 7, -10), (-4, -3, 8, 4), (5, 2, 7, -10))
    expr = ("*", ("col", 0, 1), ("*", ("col", 1, 0), ("col", 1, 3)))
    for label, v in (("paired", 3), ("swapped", -3)):
        child = ((2, 42, 0, v), (-2, 42, 0, -v))
        yield label, (roots, child), ((0, 1, "*", 3),), 0, expr

    # An independent branch still has its own threshold and tied rows.
    yield (
        "tiedrange",
        (
            ((7, 2, -1, 3), (0, -1, 0, 3), (3, 1, 0, 8)),
            ((2, 0, 0, -3), (1, 0, 0, 4), (5, 0, 0, 10)),
            ((0, 1, 3, 0), (0, 2, -1, 0), (0, 2, -1, 0), (0, 3, 2, 0)),
        ),
        ((0, 1, "*", 0), (1, 0, "<=", 1)),
        3,
        ("+", ("*", ("col", 0, 1), ("col", 1, 3)), ("col", 2, 2)),
    )

    # Every input is nonempty, but the branch has no legal choices.
    yield (
        "absent",
        (
            ((1, 0, 0, -1), (2, 0, 1, -1)),
            ((0, 7, 1, 0), (0, 7, -1, 0)),
            ((7, 1, 0, 0), (7, 2, 0, 0)),
        ),
        ((0, 0, "*", 2), (1, 1, "!=", 0)),
        1,
        ("+", 5, ("*", ("col", 1, 2), ("col", 2, 1))),
    )

    # A child with zero column sum doubles the other summand.
    yield (
        "nested",
        (
            ((5, 0, 0, 10), (5, 0, 0, 20), (9, -1, 0, 30)),
            ((0, 3, 2, 1), (-1, 5, 4, 0)),
            ((-2, 1, 5, 0), (2, 1, 5, 1)),
            ((3, 0, 0, 10), (-1, 0, 0, 9), (2, 0, 0, 20)),
        ),
        ((0, 1, "==", 0), (1, 2, "*", 0), (0, 3, ">", 3)),
        0,
        ("*", ("+", ("col", 1, 1), ("col", 2, 0)),
         ("-", ("col", 0, 3), ("col", 3, 0))),
    )

    # Two independent siblings, one with a restricted descendant.
    yield (
        "siblings",
        (
            ((1, -1, 4, 5), (8, 1, -5, 6), (9, 3, 0, 7)),
            ((2, 1, 0, 0), (2, 1, 0, 0), (-4, 1, 0, 0)),
            ((1, 0, 0, 2), (3, 0, 0, 4)),
            ((0, 0, 0, 1), (0, 2, 0, 2), (0, 1, 0, 4)),
        ),
        ((0, 2, "*", 0), (0, 3, "*", 3), (2, 0, "<", 3)),
        3,
        ("*", ("+", ("col", 1, 0), ("col", 0, 2)),
         ("-", ("col", 2, 3), ("col", 3, 1))),
    )

    # The branch's signed field occurs 48 times in one monomial.
    x = ("col", 1, 3)
    power = ("*", x, ("*", x, x))
    for _ in range(4):
        power = ("*", power, power)
    yield (
        "power",
        (
            ((0, 0, 0, -7),) * 2,
            ((0, 0, 0, -1000000), (0, 0, 0, 1000000), (0, 0, 0, 0)),
            ((0, 0, 0, 0), (0, 0, 0, -1000000)),
        ),
        ((0, 3, "*", 3), (1, 3, ">=", 3)),
        3,
        power,
    )

    # The unused final table still supplies sixteen physical choices.
    root = ((1, 0, 1000000, 0), (0, 0, -1000000, 0)) * 2
    middle = tuple(((i, 3, 0, 0), (-i, 0, 0, 0)) for i in range(1, 7))
    tables = (root, *middle, ((4, 4, 4, 4),) * 16)
    edges = tuple((i - 1, (i + 1) % 4, "*", i % 4) for i in range(1, 8))
    product = 1
    for i in range(1, 7):
        product = ("*", product, ("+", ("col", i, 0), ("col", i, 1)))
    yield "wide", tables, edges, 2, product
