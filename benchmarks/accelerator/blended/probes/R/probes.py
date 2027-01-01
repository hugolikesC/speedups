"""Targeted inputs for summing piecewise cubic charges."""


def probes():
    # The falling line visits -2 but skips -3 and -4. The two cuts of
    # a skipped singleton must cancel, even beside a visited root.
    skipped = (8, -13, 4, 5, (
        "+", ("if", "y", "==", 1, 5, 6, "x", -1),
        ("if", "y", "!=", 1, 7, 12, 3, -8),
    ))

    # Both operands change at 5 and 8. The level y=1 spans precisely
    # the three points where the concave quadratic is nonnegative.
    ties = (14, 1, -2, 3, (
        "*", ("if", "x", ">=", -1, 12, -35, "x", 2),
        ("if", "y", "==", 0, 1, -1, "y", -4),
    ))

    # Alternating signs in all four cubic coefficients test extraction
    # of negative digits separated by empty slots.
    signed = (27, 17, -141, 11, (
        "*", ("-", "y", "x"), ("+", ("*", "x", "x"), ("*", "y", "y")),
    ))

    # The exact affine substitution has norm 10000. Its cancellation
    # leaves x squared minus one, just below a packing boundary.
    zero = ("+", ("+", "y", ("*", 3, "x")), 9997)
    affine = (19, -9, -29990, 3, (
        "+", ("*", zero, ("if", "x", ">", 0, 1, -4, "y", 3)),
        ("-", ("*", "x", "x"), 1),
    ))

    # Only the final sample rounds to -2 and meets the double root.
    # The preceding m-1 entries cost one each and the final costs -8.
    m = 10**15
    last = (m, -1, -2, m, (
        "if", "y", "<", 0, 1, 1,
        ("if", "x", "==", 1, -2*(m-1), (m-1)**2, ("*", 4, "y"), 23), 1,
    ))

    # Flat y just beyond the substitution limit, with 36 constant factors
    # and the highest cubic slot. Counting repeated subtrees gives 79 nodes.
    two = ("*", 10000, 10000)
    four = ("*", two, two)
    power = four
    for _ in range(3):
        power = ("*", power, power)
    wide = (6, 0, -10001, 1, (
        "*", ("*", power, four),
        ("if", "y", "==", 0, 1, 10001, ("*", "y", ("*", "y", "y")), 1),
    ))
    return skipped, ties, signed, affine, last, wide
