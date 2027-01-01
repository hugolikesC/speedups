"""Small regressions for rounded cubic sums and interval boundaries."""


def probes():
    # The decreasing numerator stays in one floor bin. The root is repeated.
    flat = ("if", "y", "==", 1, 2, 1, ("*", "x", "y"), 10000)

    # The endpoint floors imply y = -x despite the nonintegral raw slope.
    # Replacing y in the cubic should cancel two of its terms exactly.
    affine = ("if", "y", "!=", 1, 7, 10,
              ("*", ("*", "y", "x"), ("+", "y", "x")), "x")

    # Descending levels skip +2 but land on -2. A second test changes there.
    skip = ("+", ("if", "y", "==", 1, 0, -4, "y", 10),
            ("if", "x", ">=", -1, 5, -6, 7, -3))

    # Adjacent integer roots create coincident cuts. Large signed cubic
    # coefficients must survive both isolated corrections in the sweep.
    linear = ("+", 7, ("-", "x", ("*", 3, "y")))
    cube = ("*", ("*", linear, linear), linear)
    charge = ("*", ("*", 10000, 10000), cube)
    adjacent = ("if", "x", "==", 1, -7, 12, charge, ("-", 0, charge))

    # Clip an inner test to the outer level interval, keeping strict ties out.
    clipped = ("if", "y", "<", 3, 0, -12,
               ("if", "x", ">", -1, 16, -55, ("*", "y", "y"), "x"), -5)

    # Each negative level occurs twice. The final two terms add their indices.
    length = 10**15
    last = length // 2
    end = ("if", "y", "==", 1, 2 * last, last * last, "x", 0)
    huge = ("+", ("*", "y", ("*", "y", "y")), end)

    return (
        (6, -2, -1, 13, flat),
        (7, -9, 1, 10, affine),
        (11, -13, 19, 4, skip),
        (12, 5, -11, 7, adjacent),
        (20, 5, -40, 13, clipped),
        (length, -1, -1, 2, huge),
    )
