"""Independent physical choices grouped by a field of the first table."""


def cases():
    # No column contributes to the value. Every table contributes to the count.
    root = ((1, 9, 4, 2), (0, 4, -2, 2), (1, 9, 4, 2),
            (0, 4, 0, 1), (7, 9, 4, 1))
    boxes = ((8, 1, 2, 3),) * 3
    labels = ((-7, 3, 3, 0), (-8, 3, 3, 0)) * 2
    yield "copies", (root, boxes, labels), ((0, 2, "*", 0), (1, 0, "*", 0)), 2, -7

    # Two differently paired root fields within one group.
    root = ((-2, 3, 2, 5), (2, 5, 1, -3), (0, -2, -1, 0),
            (5, 2, 3, -3), (3, -3, 1, 5))
    tags = ((4, 2, 1, 0), (3, 9, 0, 1), (4, 2, 1, 0), (9, 0, 0, 3))
    expr = ("-", ("*", ("col", 0, 0), ("col", 0, 1)), ("col", 0, 2))
    yield "paired", (root, tags), ((0, 3, "*", 1),), 3, expr

    # Only a deep descendant is read. A sibling branch still supplies choices.
    root = ((0, 7, 3, 0), (2, -1, 3, 1), (2, 7, 3, 0), (0, 7, 3, 0))
    one = ((3, 0, 1, 4),)
    tail = ((1, 3, -9, 0), (1, 3, -9, 0), (2, 4, 7, 0), (4, 4, 4, 1))
    edges = ((0, 3, "*", 0), (1, 0, "*", 2), (2, 1, "*", 3), (1, 2, "*", 1))
    yield "tail", (root, one * 2, one, tail, one * 3), edges, 1, ("col", 3, 2)

    # Identical table objects in two slots are two independent draws.
    root = ((2, 1, 0, 1), (-1, 0, 0, 2), (2, 1, 0, 1))
    draws = ((0, -2, 1, 1), (0, -2, 1, 1), (0, 1, 3, 2), (3, 3, 0, 0))
    diff = ("-", ("col", 1, 1), ("col", 2, 1))
    expr = ("*", ("col", 0, 0), ("*", diff, diff))
    yield "twins", (root, draws, draws), ((0, 0, "*", 1), (0, 0, "*", 1)), 0, expr

    # Both contributing children have mean zero. Their second moments survive.
    root = ((0, 2, 4, 0), (1, -1, -4, 1), (1, 0, 0, 2),
            (3, 0, -4, 0), (1, -2, 4, 1), (1, 1, -4, 0))
    a = ((3, 1, 2, 0), (-3, 1, 2, 0), (0, 1, 2, 0))
    b = ((1, 4, 1, -2), (0, 4, 2, 2))
    x, y = ("*", ("col", 0, 1), ("col", 1, 0)), ("col", 2, 3)
    edges = ((0, 1, "*", 0), (0, 1, "*", 3), (0, 2, "*", 0))
    yield "signed", (root, a, b, one * 5), edges, 2, ("*", ("+", x, y), ("-", x, y))

    # This unreferenced empty table sits between two referenced tables.
    edges = ((0, 2, "*", 1), (1, 1, "*", 0), (2, 3, "*", 2))
    expr = ("+", ("col", 0, 2), ("col", 3, 1))
    yield "empty", (root, one, (), draws), edges, 2, expr

    # Six binary sums or differences give 64 terms across eight independent slots.
    m = 1_000_000
    root = ((-2, m, 0, 0), (-4, -m, 1, 1), (3, m, 1, 2), (1, 0, 2, 2))
    tables = (
        root,
        ((1, 3, 0, 0), (1, 3, 0, 0), (-1, -2, 1, 0), (5, 0, 2, 1)),
        tuple((7, 5, c, 2) for c in (-1, 0, 1, 1)),
        tuple((1, 0, 4, d) for d in (2, 1, 1, -1)),
        ((-2, 0, 4, 3), (3, 0, 1, 1)),
        ((0, 2, 5, 0), (0, 4, 4, 0)),
        ((0, 1, 1, 0), (1, 1, -1, 0)),
        ((0, 0, 2, -1), (0, 0, 2, 2)),
    )
    edges = tuple(((i - 1) // 2, i % 4, "*", (i + 2) % 4) for i in range(1, 8))
    r, a, b = ("col", 0, 0), ("col", 1, 0), ("col", 1, 1)
    c, d, e = ("col", 2, 2), ("col", 3, 3), ("col", 4, 0)
    f, g, h = ("col", 5, 1), ("col", 6, 2), ("col", 7, 3)
    left = ("*", ("+", r, a), ("-", b, c))
    mid = ("*", ("+", d, e), ("-", f, g))
    right = ("*", ("+", g, h), ("+", h, 1))
    yield "wide", tables, edges, 1, ("*", left, ("*", mid, right))

    # All 47 occurrences of x use the same selected row.
    root = ((1, m, 0, 2), (2, -m, 0, -1), (1, m, 0, 2),
            (4, 1, 1, 0), (4, -1, 1, 0))
    draws = ((7, 0, -m, 3), (8, 1, m, 4), (7, 0, -m, 3))
    x = ("col", 1, 2)
    square = ("*", x, x)
    power = square
    for _ in range(3):
        power = ("*", power, power)
    for _ in range(5):
        power = ("*", power, square)
    for _ in range(21):
        power = ("*", power, x)
    expr = ("*", power, ("col", 0, 1))
    yield "powers", (root, draws), ((0, 3, "*", 2),), 3, expr
