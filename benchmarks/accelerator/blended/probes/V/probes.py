"""Focused examples for the rounded polynomial sum."""


def probes():
    # A nonzero slope looks flat through the final exact division.
    # The whole line is -1, the repeated root of the test.
    flat = ("if", "y", "==", -1, -2, -1,
            ("*", ("-", 5, "x"), ("*", "x", "y")), 900)

    # Descending levels visit -1 but jump past the adjacent root -2.
    jump = ("if", "y", "!=", 1, 3, 2, ("+", "x", "y"), 99)

    # Aligned cuts surround two consecutive singletons. Both change
    # the initial polynomial before the long final run replaces it.
    factor = ("if", "x", "<", 0, 1, -2, -2,
              ("if", "x", "<", 0, 1, -4, "x", ("+", "y", 5)))
    square = ("if", "x", "==", 1, -5, 6, ("*", "y", "y"), ("*", "x", "x"))

    # The first equality has one integer root. The second band
    # contains only 1/2 and cannot contribute at any integer level.
    half = ("if", "y", "<=", 4, -4, 1, -10000, ("-", 5, "y"))
    mixed = ("if", "y", "==", 2, -3, 1, 12, half)

    # All ten coefficients survive this product. The constant test
    # selects scalar minus cubic, with the quadratic on the right.
    a = ("+", ("+", "x", 1), ("*", 2, "y"))
    b = ("+", ("+", "x", 3), "y")
    c = ("+", ("+", "x", 2), ("*", 3, "y"))
    dense = ("if", "x", ">=", 0, 0, 0, ("-", 7, ("*", a, ("*", b, c))), 4)

    # Only the final position passes. Its neighbour gives exact zero.
    # The last y is -10**30, giving a total of 7*k - 10**90.
    m = 10**15
    k = m - 1
    last = ("if", "x", ">", -1, 2*k, 1-k*k, ("*", "y", ("*", "y", "y")), 7)

    return (
        (13, -1, -1, 13, flat),
        (9, -7, 18, 3, jump),
        (10, -3, 17, 4, ("*", factor, square)),
        (12, 1, -3, 3, mixed),
        (95, -55, -21, 89, dense),
        (m, -m, -m, 1, last),
    )
