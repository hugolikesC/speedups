"""Arithmetic probes for signed cuts, packed coefficients and prefix changes."""


def probes():
    limit = 10**15

    # y starts 2,-1,-3. One of the adjacent roots -1,-2 is skipped.
    # The two cuts for the missing level must cancel even with !=.
    skip = ("if", "y", "!=", -1, -3, -2, -3, ("-", "x", "y"))

    # The descending numerator reaches -7 exactly on the last row.
    # Every floor is -1, so the split on x remains inactive.
    hidden = ("if", "x", "<", 0, 1, -3, 9999, -9999)
    flat = ("if", "y", "==", 1, 2, 1, ("*", "x", "y"), hidden)

    # The two cuts at x=2 coincide. Changes at 3,4,5,6 then give
    # consecutive singleton corrections to a product of two branches.
    left = ("if", "x", "==", 1, -5, 6, ("+", "x", 4), ("-", "y", "x"))
    right = ("if", "y", "==", 1, -2, 0, ("*", "x", "x"), ("*", "y", "y"))
    joined = ("*", left, right)

    # Expand all 40 leaves. Substitution of y=limit*(1-x) into the
    # cube gives alternating large coefficients after 37 scale factors.
    two = ("*", -10000, -10000)
    four = ("*", two, two)
    eight = ("*", four, four)
    sixteen = ("*", eight, eight)
    scale = ("*", ("*", sixteen, sixteen), ("*", four, -10000))
    wide = ("*", scale, ("*", "y", ("*", "y", "y")))

    # (x-5)*(x-limit)-1 < 0 starts at 5. The negative xy term plus
    # one places the magnitude just below the packed unit for xy.
    near = ("if", "x", "<", 1, -limit - 5, 5 * limit - 1,
            ("-", 1, ("*", "x", "y")), 0)

    # In each five-row block y=-j and x+5*y runs from -5 to -1.
    # The last block adds 5*m^3, cancelling the leading cubic in
    # -15*sum(j^2). The exact total is -5*m*(3*m+1)//2.
    m = limit // 5
    rate = ("if", "y", "==", 1, m, 0, 4, 5)
    cancel = ("*", ("*", "y", "y"), ("+", "x", ("*", rate, "y")))

    return (
        (8, -5, 4, 2, skip),
        (6, -1, -2, 7, flat),
        (9, 2, -3, 3, joined),
        (4, -limit, limit, 1, wide),
        (11, -4, 8, 5, near),
        (limit, -1, -1, 5, cancel),
    )
