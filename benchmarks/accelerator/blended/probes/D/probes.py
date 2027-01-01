"""Six exact checks of branch boundaries and polynomial summation."""


def probes():
    # The falling sequence 4, 2, -1, -3, -5, ... reaches one root and
    # skips the other. Both edges of the skipped level map to x=4.
    skipped = (11, -7, 13, 3, ("if", "y", "==", 1, 2, -8, 73, "y"))

    # Adjacent roots -1 and -2 meet at x=10. A second partition changes
    # there too, so merging must advance both inputs on the tied boundary.
    band = ("if", "y", "!=", -1, -3, -2, -3, "y")
    weight = ("if", "x", ">=", 0, 1, -10, "x", 1)
    adjacent = (18, -1, 4, 5, ("*", band, weight))

    # Nonzero slope, constant floor -1. The double root selects the arm
    # containing x²(x+1) strictly between 5 and 15.
    cubic = ("*", ("*", "x", "x"), ("-", "x", "y"))
    middle = ("if", "x", "<", 1, -20, 75, cubic, 5)
    flat = (23, -1, -1, 23, ("if", "y", "==", 1, 2, 1, middle, "y"))

    # Translating the mixed cubic at x=5 changes the lower coefficients
    # of both x²y and xy², as well as the offset of the rounded line.
    p = ("+", "x", "y")
    q = ("+", ("*", 2, "x"), ("-", 3, "y"))
    r = ("+", ("-", "y", "x"), 1)
    shifted = (31, 11, -19, 7, ("if", "x", ">", 0, 1, -4, ("*", ("*", p, q), r), -9))

    # C(x-7)(x-8)+1 is positive at every integer, but only by one at
    # its two nearest points. An imprecise discriminant may include both.
    c = 10**28
    narrow = (16, 5, 2, 9, ("if", "x", "<=", c, -15*c, 56*c+1, 999, "y"))

    # At the midpoint y first exceeds half the largest threshold.
    # The second half sums cubes of consecutive integers scaled by m³.
    m = 10**15
    cubes = ("*", "y", ("*", "y", "y"))
    large = (m, m, m, 1, ("if", "y", ">", 0, 1, -(m*m//2), cubes, -7))
    return skipped, adjacent, flat, shifted, narrow, large
