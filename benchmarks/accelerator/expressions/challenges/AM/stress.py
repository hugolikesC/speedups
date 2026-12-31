"""Small grouped queries stressing root-only plans and constant expressions."""


def cases():
    yield "empty", ((),), (), 3, 17
    yield "zero", (((0, 3, -4, 5),),), (), 0, 0

    # One group exceeds signed 32-bit range after multiplying by the count.
    a = (7, 1, 3, -1)
    b = (7, 1, 3, -2)
    yield "negative", ((a, a, b, a) * 1024,), (), 3, -1_000_000

    # A 32-level spine with 16 paired factors reaches 48 leaves and 95 nodes.
    m = 1_000_000
    tower = -m
    for step in range(31):
        factor = ("*", m, m) if 1 <= step <= 16 else m
        tower = ("*", tower, factor)
    rows = ((-1, 4, 8, 9), (1, -5, 8, 9), (-1, 4, 8, 9))
    yield "tower", (rows,), (), 1, tower

    rows = ((1, m, 0, -3), (0, -m, 0, m), (0, 0, 1, -4),
            (1, m, 0, -3), (1, -m, 1, -m), (1, m, 0, 2))
    yield "bare", (rows,), (), 1, ("col", 0, 3)

    # The two groups have identical individual distributions of x, y and z.
    x, y, g, z = (("col", 0, col) for col in range(4))
    delta = ("-", x, y)
    formula = ("+", ("*", delta, delta), ("-", 7, z))
    rows = ((2, -2, 5, 6), (-2, -2, -4, 8),
            (-2, 2, 5, 8), (2, 2, -4, 6))
    yield "pairing", (rows,), (), 2, formula

    # Each product has 32 distributed terms. The factors are permuted.
    left = ("*", ("*", ("+", x, y), ("+", x, z)),
            ("*", ("-", g, x), ("*", ("+", g, y), ("+", z, -17))))
    right = ("*", ("*", ("-", z, 17), ("+", y, g)),
             ("*", ("-", g, x), ("*", ("+", z, x), ("+", y, x))))
    rows = ((m, 3, -8, -m + 1), (2, 0, 1, 17),
            (m, 3, -8, -m + 1), (-2, 8, -8, 0))
    yield "identity", (rows,), (), 2, ("-", left, right)

    # The formula mentions no table. Its multiplicity still depends on every edge.
    root = ((80, 2, 0, 0), (-5, 3, 0, 0), (80, 1, 0, 0),
            (0, 0, 0, 0), (10, 7, 0, 0))
    children = tuple((key, 0, limit, 0) for key, limit in
                     ((7, 2), (9, 1), (8, 3), (7, 2), (42, 0), (13, 7)))
    leaves = tuple((0, 0, 0, key) for key in (7, 8, 7, 9, 13, 7, 8))
    extra = ((1, 0, 0, 0),) * 3
    edges = ((0, 1, ">=", 2), (1, 0, "==", 3), (0, 2, "*", 1))
    formula = ("*", -3, ("-", 2, ("+", 9, -2)))
    yield "branches", (root, children, leaves, extra), edges, 0, formula
