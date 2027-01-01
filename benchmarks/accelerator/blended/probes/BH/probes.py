"""Small examples for changes of a cubic on a rounded line."""


def probes():
    x, y = "x", "y"
    xx, xy, yy = ("*", x, x), ("*", x, y), ("*", y, y)
    xxx, yyy = ("*", xx, x), ("*", yy, y)

    # The decreasing line jumps directly from root 2 to root -1.
    # The gap between the roots occupies no sample.
    jump = (8, -7, 13, 3, ("if", y, "==", 1, -1, -2, 9, -1))

    # Two consecutive four-sample plateaus replace the same cubic.
    # Both corrections must use the original cubic as their baseline.
    plateaus = (19, 1, -5, 4,
                ("if", y, "==", 0, 1, 0, ("*", xx, ("-", y, 2)),
                 ("if", y, "==", 0, 1, -1, ("+", ("*", x, yy), xxx), yyy)))

    # Floor division fixes y at -1. Only x = 8 reaches the inner peak.
    flat = (17, 0, -1, 7,
            ("if", y, "!=", 1, 2, 1, 10000,
             ("if", x, ">=", -1, 16, -64, ("-", y, x), ("-", xx, 1))))

    # All 40 leaves fit in a shallow tree. A large negative factor
    # leaves the y coefficient negative and the two lower ones positive.
    scale = 10000
    for _ in range(5):
        scale = ("*", scale, scale)
    scale = ("*", scale, ("*", -10000, ("*", 10000, 10000)))
    scale = ("*", scale, ("*", 10000, 10000))
    packed = (11, 3, -5, 2, ("*", scale, ("-", y, ("+", x, 1))))

    # Both factors switch, some changes coincide, and their degrees
    # add to three. The strict test excludes both 4 and 9.
    mixed = (23, 5, -36, 7,
             ("*", ("if", x, "<", -1, 13, -36, ("+", x, y), ("-", x, y)),
              ("if", y, "!=", 1, -1, -2, ("-", yy, xx), ("-", 1, xy))))

    # y = -n*x. The double root selects the last point only.
    # Summing -n*x^3 and adding the final y^3 gives an exact oracle.
    n = 10**15
    r = n - 1
    last = (n, -n, 0, 1,
            ("+", ("*", xx, y), ("if", x, "<=", 1, -2*r, r*r, yyy, 0)))
    return jump, plateaus, flat, packed, mixed, last
