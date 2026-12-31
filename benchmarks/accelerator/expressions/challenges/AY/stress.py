"""Physical row multiplicity in grouped arithmetic joins."""


def cases():
    # Equal rows can be the same tuple object or different tuple objects.
    a = (4, -2, 9, -6)
    root = (a, (-3, 1, 9, 1), (4, -2, 99, -6), tuple(x for x in a), a)
    x = ("col", 0, 0)
    yield "echoes", (root,), (), 3, ("*", x, ("-", x, ("col", 0, 1)))

    # Repetition on both branches multiplies for each physical parent.
    root = ((7, 2, -5, 4),) * 2 + ((8, 0, 10, -1),)
    first = ((3, 0, 7, 0),) * 3 + ((-1, 0, 7, 0),) + ((5, 0, 8, 0),) * 2
    second = ((7, -2, 0, 0),) * 2 + ((7, 1, 0, 0),) + ((8, 2, 0, 0),) * 3
    expr = ("*", ("col", 0, 1), ("*", ("col", 1, 0), ("col", 2, 1)))
    yield "fanout", (root, first, second), ((0, 0, "==", 2), (0, 0, "==", 0)), 2, expr

    # Strict and inclusive sibling tests use the same physical table.
    root = ((2, 0, 0, -1),) * 2 + ((3, 0, 0, 2), (4, 0, 0, 8))
    upper = ((0, 2, 5, 0),) * 3 + ((0, 3, -1, 0),) * 2 + ((0, 4, 4, 0),)
    expr = ("-", ("col", 1, 2), ("col", 2, 2))
    yield "upper", (root, upper, upper), ((0, 0, "<", 1), (0, 0, "<=", 1)), 3, expr

    # Duplicated intermediate rows multiply their own descendant counts.
    root = ((10, 4, 0, 5),) * 2 + ((-1, 3, 0, 2),)
    middle = ((7, 0, 2, 1),) * 2 + ((4, 0, 3, 3),) * 3 + ((99, 0, 4, 9),)
    leaf = ((-2, 1, 0, 0),) * 3 + ((5, 3, 0, 0),) * 2 + ((8, 4, 0, 0),)
    expr = ("+", ("col", 1, 0), ("col", 2, 0))
    yield "lower", (root, middle, leaf), ((0, 1, ">", 2), (1, 3, ">=", 1)), 0, expr

    # The sum of all child values vanishes while the count stays positive.
    root = ((0, 0, -3, 1),) * 3 + ((0, 0, 4, 1),) + ((0, 0, 9, -2),) * 2
    child = ((-3, 6, 0, 0),) * 2 + ((4, -4, 0, 0),) * 3
    yield "exclusion", (root, child), ((0, 2, "!=", 0),), 2, ("col", 1, 1)

    # Even a constant depends on the number of rows in each unused table.
    root = ((3, -7, 52, 1),) * 5 + ((3, 7, 52, 1),) * 3
    extra = tuple(((i, -i, i, 9),) * n for i, n in enumerate((2, 4, 2, 4, 2, 2, 2)))
    edges = tuple((i - 1, (i + 1) % 4, "*", i % 4) for i in range(1, 8))
    yield "independent", (root,) + extra, edges, 1, -11

    # Same incoming key and expression value, different outgoing keys.
    root = ((2, 7, 0, -5),) * 2 + ((-2, 8, 0, 3),)
    middle = ((7, 5, 10, 0),) * 2 + ((7, 5, 20, 0),) + ((8, 5, 20, 0),) * 3
    leaf = ((0, 0, -1, 10),) * 3 + ((0, 0, 3, 20),) * 2
    expr = ("+", ("*", ("col", 1, 1), ("col", 2, 2)), ("col", 0, 0))
    yield "routing", (root, middle, leaf), ((0, 1, "==", 0), (1, 2, "==", 3)), 3, expr

    # All ordered pairs count, including a row paired with itself.
    rows = ((-1_000_000, 5, 0, -7),) * 3 + ((1_000_000, 5, 0, -7),) * 2
    rows += ((42, 1, 0, 10),) * 2
    diff = ("-", x, ("col", 1, 0))
    square = ("*", diff, diff)
    yield "selfpairs", (rows, rows), ((0, 3, "==", 3),), 3, ("*", square, square)
