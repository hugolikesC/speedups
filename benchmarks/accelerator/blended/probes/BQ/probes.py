"""Boundary examples for sums over a rounded line."""


def probes():
    # Adjacent roots at -1 and 0 share an endpoint as y decreases.
    adjacent = (17, -4, 17, 5,
                ("if", "y", "==", 1, 1, 0, ("*", "x", "y"), ("+", "y", 2)))

    # A jump from -2 to 1 skips only the first root. The strict x test
    # has two real roots but no true integer in between them.
    gap = (9, 7, -18, 2,
           ("if", "y", "!=", 1, -1, 0,
            ("if", "x", "<", 10, -10, 0, 10000, "y"), -53))

    # One exact tangent at x=1 between two misses by a single unit.
    h = 10**15 - 1
    tangent = (5, -1, h + 1, 1,
               ("if", "y", ">=", -1, 2*h, -h*h, "y", -1))

    # All ten monomials change sign at once, with large signed coefficients.
    line = ("-", ("-", "x", "y"), 10000)
    flip = (13, -5, 9, 3,
            ("*", ("if", "x", "<", 0, 1, -6, 10000, -10000),
             ("*", ("*", line, line), line)))

    # The x split cuts the first of two flat y spans in half. A suffix
    # correction on one piece must leave the prefix for the others intact.
    flat = (20, 2, -9, 7,
            ("+", ("if", "y", "==", 1, -4, 3, ("*", "y", "y"), "y"),
             ("if", "x", "<", 0, 1, -10, ("*", "x", "y"), "x")))

    # A constant negative fraction floors to -1. Both outer tails of the
    # downward quadratic include their integer roots at x=2 and x=5.
    fixed = (8, 0, -1, 7,
             ("if", "y", "==", 0, 1, 1,
              ("if", "x", "<=", -1, 7, -10,
               ("*", "y", ("*", "x", "x")), ("-", "y", "x")), 10000))

    return adjacent, gap, tangent, flip, flat, fixed
