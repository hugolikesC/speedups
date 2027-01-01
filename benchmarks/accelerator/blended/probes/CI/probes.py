"""Boundary cases for piecewise sums along a rounded line."""


def probes():
    # A downward jump from 0 to -2 skips the first of two adjacent
    # equality levels. Only x=2 should receive the exceptional value.
    skip = (13, -7, 9, 3, ("if", "y", "==", 1, 3, 2, ("-", "x", "y"), -3))

    # The x roots 4 and 5 give adjacent one-row runs. Only x=4 has
    # y=1. The two partitions share cuts, with a different product
    # on each singleton and a common polynomial on either side.
    p = ("if", "x", "==", -1, 9, -20, ("-", 7, "x"), -2)
    q = ("if", "y", "!=", 1, -2, 1, ("*", "x", "y"), 5)
    touching = (9, 2, -4, 3, ("*", p, q))

    # The numerator decreases, but every y floors to -1. A repeated
    # root takes the constant-minus-cubic arm for the whole interval.
    cube = ("*", "x", ("*", "x", "x"))
    flat = (15, -1, -2, 17, ("if", "y", "==", 1, 2, 1, ("-", 7, cube), "y"))

    # The fractional slope rounds exactly to y=x-2 over these 11 rows.
    # A repeated root at 1/2 gives an empty closed interval of integers.
    line = ("+", "y", ("*", 3, "x"))
    square = ("*", ("-", 7, "y"), ("+", "x", "y"))
    hole = ("if", "y", "<=", 4, -4, 1, 10000, ("*", line, square))
    affine = (11, 12, -22, 11, hole)

    # Here y=-j for each pair of rows 2j-2, 2j-1. The discriminant
    # is only four. Omit the cubes at j=k and j=k-2, two rows each.
    n = 10**15
    k = n//2
    cubes = ("*", "y", ("*", "y", "y"))
    near = ("if", "y", "!=", -1, 2-2*k, -k*(k-2), cubes, -9999)
    paired = (n, -1, -1, 2, near)

    # A difference of one in a huge numerator changes only the final
    # floor from zero to -1. Its correction contains a mixed cubic.
    last = ("-", ("*", ("*", "x", "x"), "y"), 10000)
    edge = (n, -1, n-2, n, ("if", "y", "<", 0, 1, 0, last, -2))

    return skip, touching, flat, affine, paired, edge
