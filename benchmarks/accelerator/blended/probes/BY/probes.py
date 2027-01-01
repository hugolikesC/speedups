"""Signed floors and clipped cubic intervals for the blended sum."""


def probes():
    # Two positions take opposite branches at zero. The last floor is -1.
    short = (2, -1, 0, 5, ("if", "y", "<", 0, 1, 0, "y", 7))

    # A flat line rounds to -1. Its active branch contains a constant
    # comparison and subtracts a polynomial from a scalar.
    flat = (17, 0, -1, 10**15,
            ("if", "y", "==", 0, 1, 1,
             ("if", "x", ">=", 0, 0, 0, ("-", 9, ("*", "x", "y")), 5), 3))

    # The decreasing line visits -1 but skips +1. The missing level
    # produces coincident changes at one position.
    skipped = (11, -17, 13, 5, ("if", "y", "==", -1, 0, 1, 73, "x"))

    # Both factors change at x=5. Adjacent roots 5 and 6 make two
    # singleton runs that must not displace the surrounding polynomial.
    left = ("if", "x", "==", 1, -11, 30, ("+", "x", 2), "y")
    right = ("if", "y", "<", 0, -1, 2, ("*", "x", "y"), ("*", "y", "y"))
    merged = (15, 3, 0, 5, ("*", left, right))

    # The interruption begins at x=4 with a nonzero floor remainder.
    # Translating its mixed cubic must retain every lower-degree term.
    p = ("-", ("+", "x", "y"), 3)
    q = ("+", 7, ("-", ("*", 2, "x"), "y"))
    r = ("+", ("+", "x", 1), ("*", 3, "y"))
    island = (23, -5, 15, 7,
              ("if", "x", "<=", 1, -16, 48, ("*", p, ("*", q, r)), ("-", "x", "y")))

    # A double root selects the second of four equal plateaus.
    m = 10**15
    base = ("+", "x", "y")
    large = (m, -1, -1, m//4,
             ("if", "y", ">=", -1, -4, -4, ("*", base, ("*", base, base)), 0))
    return short, flat, skipped, merged, island, large
