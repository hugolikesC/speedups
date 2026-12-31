"""Two-position charges near a change of sign."""


def cases():
    bound = 10**30
    # Near cancellation leaves the predicate at -1 then +1.
    # The charges are -3*4 = -12 and 1+10 = 11.
    straddle = ("if", "<", bound, 2 - bound, -1,
                ("*", -3, ("+", "x", 4)), ("+", "x", 10))

    # One predicate falls from +1 to -1, the other from +1 to zero.
    # The products are 9*(-3) = -27 and (-5)*2 = -10.
    paired = ("*", ("if", ">", -3, 1, 1, 9, -5),
              ("if", "<=", -2, 1, 1, 2, -3))

    # Zero leaves the outer test false. At one the inner double root wins.
    # The net amounts are -8 and (1+12)-3 = 10.
    tier = ("if", "!=", 1, 1, 0, ("if", "==", 1, -2, 1, ("+", "x", 12), -200), -8)
    nested = ("-", tier, ("*", 3, "x"))

    return (("straddle", straddle, -1), ("paired", paired, -37), ("nested", nested, 2))
