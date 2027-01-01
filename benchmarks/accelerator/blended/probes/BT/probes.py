def probes():
    # Exactly 40 leaves. Affine substitution turns this into -10**160*x**3.
    def product(terms):
        if len(terms) == 1:
            return terms[0]
        mid = len(terms)//2
        return "*", product(terms[:mid]), product(terms[mid:])

    huge = (10**15, -10000, 0, 1, product([10000]*37 + ["y"]*3))

    # A sign reversal at each integer root doubles all ten signed lanes
    # in the prefix difference. Both 6 and 12 are reached.
    p = ("+", ("-", 3, "x"), "y")
    cube = ("*", p, ("*", p, p))
    dense = (35, 13, -29, 6, ("if", "y", "!=", 1, -18, 72, cube, ("-", 0, cube)))

    # Reflection reverses the adjacent roots. The descending line jumps
    # from -1 to -3, hitting just one of the two.
    jumped = (21, -3, 1, 2, ("if", "y", "==", 1, 5, 6, ("*", "x", "y"), 1))

    # The constant rounded value is just beyond the affine shortcut.
    # Its double root is exact and the other branch stays inactive.
    plateau = ("if", "y", "==", 1, 20002, 100020001,
               ("*", "x", ("*", "y", "y")), -1)
    flat = (43, 0, -30001, 3, plateau)

    # Merge overlapping intervals, including a shared cut at x=5.
    band = ("if", "x", "<=", 1, -16, 55, ("-", 4, "x"), "y")
    step = ("if", "y", ">=", 0, 1, -3, "y", ("+", 9, "x"))
    merged = (31, 2, 0, 3, ("*", band, step))

    # Only the root 2 of (2x-1)(x-2) is integral. The xy term with
    # a subtracted y tests the boundary between short and full decoding.
    mixed = ("-", ("*", "x", "y"), "y")
    single = (4, -7, 4, 3, ("if", "x", "==", 2, -5, 2, mixed, 0))
    return huge, dense, jumped, flat, merged, single
