"""Boundaries for arithmetic with overlapping prefixes."""


def probes():
    # The descending line visits 1 but skips the other root, -2.
    skipped = ("if", "y", "==", 1, 1, -2,
               ("*", "x", ("*", "x", "y")), "y")

    # A repeated root at -1 holds for four days. Strict and inclusive
    # tests on the same square must disagree on that entire plateau.
    square = ("-", ("if", "y", ">=", -1, -2, -1, 11, -4),
              ("if", "y", ">", -1, -2, -1, 11, -4))

    # The two tests change arms at x=7. Cubing the common factor
    # puts all ten monomials at coincident prefix endpoints.
    factor = ("+", 1, ("+", "x", "y"))
    left = ("if", "x", "<", 0, 1, -7, factor, ("*", -2, factor))
    right = ("if", "y", ">=", 0, 1, -3, factor, ("*", 3, factor))
    product = ("*", left, ("*", right, factor))

    # A nonzero slope still produces y=-1 throughout. The inactive
    # arm would otherwise introduce another cut at x=4.
    flat = ("if", "y", "!=", 0, 1, 1,
            ("if", "x", "==", 0, 1, -4, 99, 0), ("-", "x", "y"))

    # Adjacent roots 1 and 2 share an internal boundary. A second
    # equality has just one integral root, at x=4, just before the gap.
    adjacent = ("if", "y", "!=", 1, -3, 2,
                ("if", "x", "==", 2, -11, 12, 8, 3), -7)

    # A strict test excludes exactly one term from a huge cubic sum.
    n = 10**15
    k = n - 2
    omitted = ("if", "x", "<", 1, -2*k, k*k-1, 0,
               ("*", ("*", "x", "y"), ("+", "x", "y")))
    return (
        (14, -7, 25, 4, skipped),
        (15, -1, 2, 4, square),
        (19, 2, 1, 5, product),
        (17, 1, -18, 19, flat),
        (20, 1, -2, 3, adjacent),
        (n, -1, n-1, 1, omitted),
    )
