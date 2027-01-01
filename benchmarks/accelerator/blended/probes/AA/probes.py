"""Boundary and coefficient checks for exact sums of rounded schedules."""


def probes():
    yy = ("*", "y", "y")
    cube = ("*", "y", yy)
    xy = ("*", "x", "y")
    limit = 10**15
    r = limit - 2
    return (
        # A descending jump visits -2 but skips the adjacent root -1.
        (8, -13, 19, 4,
         ("if", "y", "==", 1, 3, 2, ("*", ("-", "x", "y"), yy), -2)),

        # A nonintegral slope gives y = -x on this entire short interval.
        # The downward parabola reaches zero only at x = 3.
        (5, -11, 4, 10,
         ("if", "y", ">=", -1, -6, -9, xy, ("+", "x", "y"))),

        # All levels are -1 despite a positive slope. The cubic is inactive.
        (9, 1, -19, 19,
         ("if", "y", "!=", 1, 2, 1, cube,
          ("if", "x", "<", 2, -13, 6, ("-", "y", "x"), 4))),

        # Both factors switch at x = 5. Only the left switches again at 10.
        (17, 7, -16, 5,
         ("*", ("if", "x", "<=", 1, -14, 45, ("+", "x", "y"), ("-", "x", "y")),
          ("if", "y", "<=", 0, -1, 3, yy, xy))),

        # Two separated singleton corrections involve both mixed cubic terms.
        (16, 5, -18, 3,
         ("if", "x", "==", 1, -15, 36, ("*", xy, ("+", "x", "y")), cube)),

        # Each of -m through -1 occurs twice for m = limit/2. At x = r
        # the cost changes from -1 to -r, a correction of 1-r cents.
        (limit, 1, -limit, 2,
         ("if", "x", "<=", 1, -2*r, r*r, xy, cube)),
    )
