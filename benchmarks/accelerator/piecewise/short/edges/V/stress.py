"""Two-position pricing and capacity checks."""


def cases():
    scale = 10**30
    # Both positions are roots, but only the second is a root of the inner test.
    adjustment = ("if", "==", scale, -scale, 0,
                  ("if", "==", 1, -2, 1, ("-", "x", 13), ("+", 21, "x")),
                  -999999)

    # The first predicate gives -1 then 0 despite the large coefficients.
    rate = ("if", "!=", scale, 1 - scale, -1,
            ("if", "==", 0, 1, 0, 11, 32),
            ("if", "==", 3, -5, 2, -6, 40))
    units = ("if", "==", 0, 1, 0, -3, 7)

    # A double root at one half misses both indices. The inner test always holds.
    width = ("*", 1000000, "x")
    square = ("*", width, width)
    capacity = ("if", "==", 4, -4, 1, -17,
                ("if", "==", 0, 0, 0, ("*", square, square), 9))

    return (
        ("adjustment", adjustment, 9),  # 21 + (-12)
        ("billing", ("*", rate, units), -75),  # 11*(-3) + (-6)*7
        ("capacity", capacity, 1_000_000_000_000_000_000_000_000),  # 0 + 1000000**4
    )
