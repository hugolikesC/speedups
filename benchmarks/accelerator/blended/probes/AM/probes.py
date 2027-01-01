"""Boundary cases for sums over a rounded affine line."""


def probes():
    top = 10**15
    k = top // 2
    scale = 10**28
    return (
        # The descent jumps from -1 to -3. Two root windows share an edge.
        (8, -7, 6, 3,
         ("if", "y", "==", 1, 4, 3, ("*", "x", "y"), ("-", "x", "y"))),
        # A double root selects just the last two positions of a huge range.
        (top, -1, -1, 2,
         ("if", "y", ">=", -1, -2*k, -k*k, ("*", ("*", "x", "x"), "y"), 0)),
        # A nonzero slope still gives y = -1 throughout. Skip the cubic arm.
        (11, 1, -17, 19,
         ("if", "y", "!=", 0, 1, 1, ("*", "x", ("*", "y", "y")), ("-", "y", "x"))),
        # Intersect an open interval in x with two excluded levels of y.
        (26, 5, -11, 8,
         ("*", ("if", "x", "<", 1, -24, 95, "x", "y"),
          ("if", "y", "!=", 1, -8, 12, ("*", "x", "y"), ("*", "y", "y")))),
        # The minimum is -1 at x = 7. All variable coefficients cancel.
        (12, 5, -9, 4,
         ("-", ("if", "x", "<", scale, -14*scale, 49*scale-1, ("+", "y", 1), "x"),
          ("if", "x", "==", 0, 1, -7, "y", "x"))),
        # An exact square discriminant gives roots 1/2 and 3. Only 3 is integral.
        (14, 3, -4, 5,
         ("if", "y", "==", 2, -7, 3, ("*", "y", ("*", "y", "y")),
          ("if", "x", ">", 0, -1, 4, "y", "x"))),
    )
