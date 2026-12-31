"""Negative literals, subtraction order and repeated signs in expression trees."""


def cases():
    x = ("col", 0, 0)
    y = ("col", 1, 0)
    z = ("col", 0, 1)

    rows = ((-7, 0, 0, 0), (0, 1, 2, 3), (5, 0, 0, 0), (5, 0, 0, 0))
    yield "doubleminus", (rows,), ("-", x, -7)

    # Even a fully folded constant is repeated for every physical choice.
    yield "constants", (rows[:2], rows[1:]), ("-", -5, ("-", -3, -7))

    # The operands and their order agree. Only the parentheses change.
    left = ((-4, 1, 2, 0), (3, 0, 0, 0), (3, 0, 0, 0))
    right = ((-2, 4, 5, 6), (5, 9, 1, 0))
    yield "rightnested", (left, right), ("-", x, ("-", y, -3))
    yield "leftnested", (left, right), ("-", ("-", x, y), -3)

    paired = ((-4, -2, 0, 1), (2, 4, 0, 1), (3, -1, 0, 1), (2, 4, 0, 1))
    yield "negatedproduct", (paired,), ("-", -2, ("*", ("-", x, -3), ("-", -4, z)))

    # Two forms of the same square must cancel exactly.
    shift = ("-", x, -13)
    expanded = ("+", ("*", x, ("-", x, -26)), ("-", 0, -169))
    extremes = ((-1000000, 1, 0, 0), (0, -1, 0, 0), (1000000, 1, 0, 0))
    yield "square", (extremes,), ("-", ("*", shift, shift), expanded)

    # A right-nested chain of 31 subtractions, including the innermost one.
    padding = tuple(((0, 1, -1, 0),) * n for n in (4, 4, 4, 4, 2, 2, 1))
    tail = tuple((0, 0, 0, v) for v in (10, 14, 20, -4))
    chain = ("-", ("col", 7, 3), -1)
    for k in range(2, 32):
        chain = ("-", -k, chain)
    yield "deepchain", padding + (tail,), chain

    # Eight binomials expand to 256 terms. Only the first has reversed operands.
    pair = ((-999999,) * 4, (1000000,) * 4)
    factors = ("-", -1000000, x)
    for i in range(1, 8):
        factors = ("*", factors, ("-", ("col", i, i % 4), -1000000))
    yield "signedproduct", (pair,) * 8, factors
