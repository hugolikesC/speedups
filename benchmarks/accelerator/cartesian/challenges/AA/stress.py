"""Interior empty sources and matching nonempty controls."""


def cases():
    left = ((7, 2, -4, 0), (-2, 1, 5, 0))
    right = ((0, 0, 0, 3), (0, 0, 0, -1), (0, 0, 0, 3))
    zero = ((0, 0, 0, 0),)

    # Even a literal is evaluated once per physical combination.
    yield "literal_gap", (left, (), right), -5
    yield "literal_zeros", (left, zero * 2, right), -5

    # Both factors ignore every table between the two endpoints.
    outer = ("*", ("-", ("col", 0, 0), ("col", 0, 1)), ("+", ("col", 4, 3), 2))
    prefix = (left, ((6, 0, 0, 0),), zero * 2)
    yield "outer_gap", prefix + ((), right), outer
    yield "outer_triple", prefix + (zero * 3, right), outer

    # Only one addend names the empty source.
    mixed = ("+", ("*", ("col", 0, 2), ("col", 2, 3)), ("-", 8, ("col", 1, 2)))
    yield "addend_gap", (left, (), right), mixed

    # The expression simplifies to -16, eliminating every field reference.
    x = ("*", ("col", 2, 0), ("col", 2, 0))
    cancel = ("-", ("*", ("+", x, 4), ("-", x, 4)), ("*", x, x))
    large = ((1_000_000, 1, 2, 3), (-1_000_000, 3, 2, 1))
    yield "cancel_gap", (left, zero * 2, (), right), cancel
    yield "cancel_large", (left, zero * 2, large, right), cancel

    # One empty source is missing from the syntax. The other contributes
    # a field to half of the 256 distributed terms.
    four = ((0, 1, -1, 2), (1, 2, 1, -2), (-3, -1, 0, 1), (2, 2, 1, 1))
    tables = (four, (), four, four, four, four, (), four)
    expr = ("+", ("col", 0, 0), 5)
    for i, source in enumerate((2, 3, 4, 5, 6, 7, 0), 1):
        expr = ("*", expr, ("+", ("col", source, i % 4), 5))
    yield "two_gaps", tables, expr
