"""Two-position costs at adjacent quadratic roots."""


def cases():
    limit = 10**30
    # Both roots qualify. The selected formula gives 7 and 7 - 11 = -4.
    ties = ("if", "==", limit, -limit, 0,
            ("-", 7, ("*", 11, "x")), 1000000)

    # The arch is positive only between positions. The two products
    # are 2 times 7 = 14 and 3 times -5 = -15.
    strict = ("*", ("if", ">", -1, 1, 0, 101, ("+", 2, "x")),
              ("if", "!=", 0, 1, 0, -5, 7))

    # The outer polynomial gives 0 and -1. At the second position
    # the inner tie qualifies, so the costs are 4 and 1 - 17 = -16.
    split = ("if", "<", -limit, limit - 1, 0,
             ("if", ">=", 3, -3, 0, ("-", "x", 17), 23), 4)

    return (("ties", ties, 3), ("strict", strict, -1), ("split", split, -12))
