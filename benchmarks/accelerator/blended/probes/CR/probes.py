"""Small checks of where a rounded schedule changes its active formula."""


def probes():
    # Descending levels skip the root 2 but land exactly on the root -3.
    jumps = ("if", "y", "==", 1, 1, -6, 17, ("*", "x", "y"))

    # A double root admits the whole level y = 1. Exclude just its two
    # endpoints, x = 13 and x = 17, from the inner square.
    middle = ("if", "x", "!=", 1, -30, 221, ("*", "x", "x"), -2)
    plateau = ("if", "y", ">=", -1, 2, -1, middle, "y")

    # The right factor cancels until x = 5. It masks the change at 2
    # but must let the left factor change at 8.
    rate = ("if", "x", "<", 0, 1, -2, 1, ("if", "x", "<", 0, 1, -8, 2, 3))
    units = ("-", ("if", "y", "<", 0, 1, -4, 4, "x"), 4)

    # Both copies of the same sum are expanded before the last factor
    # isolates x = 3 and x = 9. All four cubic monomials survive.
    pair = ("+", "x", "y")
    boost = ("if", "x", "==", 1, -12, 27, 7, 0)
    cubic = ("*", ("*", pair, pair), ("+", ("-", "x", ("*", 3, "y")), boost))

    # A flat line rounds to -1. Of the roots 1/2 and 3, only 3 is a row.
    hit = ("if", "x", "==", 2, -7, 3, -99, ("-", "x", "y"))
    flat = ("if", "y", "==", 0, 1, 1, hit, 42)

    # The strict test accepts only the final three rows. Replacing their
    # cubes 1, 0, 0 by three 17s adds 50 to twice the sum of cubes.
    n = 10**15
    centre = n - 2
    end = ("if", "x", ">", -1, 2*centre, 2-centre*centre, 17,
           ("*", "y", ("*", "y", "y")))

    return (
        (11, -7, 19, 4, jumps),
        (25, 1, -8, 5, plateau),
        (12, 3, 2, 4, ("*", rate, units)),
        (14, 5, -9, 7, cubic),
        (9, 0, -1, 6, flat),
        (n, -1, n-1, 2, end),
    )
