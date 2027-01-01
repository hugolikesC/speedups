"""Control points for exact branch intervals and signed packed coefficients."""


def probes():
    # Every x in [5, 13) uses the mixed cubic. Translating this isolated
    # run must shift the affine numerator and all ten coefficients.
    factor = ("-", ("+", "x", ("*", 2, "y")), 1)
    cubic = ("*", factor, ("*", factor, factor))
    isolated = (23, -3, 22, 5, ("if", "y", "<=", 1, 2, -3, cubic, ("-", "x", 7)))

    # Levels -1 and 1 occur on successive rows, skipping zero. The other
    # operand changes on rows 4 and 5, producing three consecutive singletons.
    singletons = (29, 9, -30, 4, ("-",
        ("if", "y", "==", 1, 0, -1, ("*", "x", "y"), 2),
        ("if", "x", "!=", 1, -9, 20, 3, "x")))

    # Every step rounds up from -2 to -1. Only the double root contributes.
    descending = (10, -11, 9, 10,
                  ("if", "y", ">=", -1, -10, -25, ("-", 3, "y"), ("+", "x", "y")))

    # A nonzero slope stays on level -1. The live test has one fractional
    # root and one integral root which strict comparison must exclude.
    flat = (24, 1, -42, 50, ("if", "y", "<", 0, 1, 0,
        ("if", "x", "<", -2, 5, -2, ("*", "x", "y"), 1),
        ("*", 10000, ("*", "x", "x"))))

    # A negative low term puts x squared minus one and the change 1-y
    # exactly on two different packed bit-length cutoffs.
    square = ("*", "x", "x")
    cutoffs = (37, 1, 3, 8, ("if", "x", "<", 0, 1, -8,
                              ("-", square, "y"), ("-", square, 1)))

    # Use all 79 nodes. Folding y = n*(x-1) into a cubic creates large
    # alternating coefficients. Only the final point reverses sign.
    n = 10**15
    factors = [10000] * 35
    while len(factors) > 1:
        pairs = [("*", factors[i], factors[i+1]) for i in range(0, len(factors)-1, 2)]
        if len(factors) % 2:
            pairs.append(factors[-1])
        factors = pairs
    sign = ("if", "x", "==", 0, 1, 1-n, -10000, 10000)
    scaled = (n, n, -n, 1, ("*", factors[0], ("*", sign, ("*", "y", ("*", "y", "y")))))
    return isolated, singletons, descending, flat, cutoffs, scaled
