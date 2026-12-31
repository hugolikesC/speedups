"""Conditional cost expressions and manually specified expression trees."""


def cases():
    x = "x"
    horizon = 10**15
    limit = 10**30
    left, right = horizon - 4, horizon - 2
    linear, constant = -(left + right), left * right

    # Six independent adjustments share a threshold. Addition associates
    # to the left. The tree is specified without reading the source.
    charges = ("if", "<", 1, linear, constant, 1, 0)
    for op, amount in (("<=", 2), ("==", 4), ("!=", 8), (">=", 16), (">", 32)):
        charges = ("+", charges, ("if", op, 1, linear, constant, amount, 0))

    quartic = ("*", ("*", ("*", x, x), x), x)
    paired = ("*", ("+", x, 2), ("-", x, 2))
    last = horizon - 1
    return (
        (
            "six-charges",
            "sum((1 if a*x*x + b*x + c < 0 else 0) + "
            "(2 if a*x*x + b*x + c <= 0 else 0) + "
            "(4 if a*x*x + b*x + c == 0 else 0) + "
            "(8 if a*x*x + b*x + c != 0 else 0) + "
            "(16 if a*x*x + b*x + c >= 0 else 0) + "
            "(32 if a*x*x + b*x + c > 0 else 0) for x in range(n))",
            dict(n=horizon, a=1, b=linear, c=constant),
            (horizon, charges),
        ),
        (
            "peak-rate",
            "sum((-7 + peak*x - (x+1)*(x-2) if a*x*x + b*x + c < 0 "
            "else reserve - -4*x) for x in range(n))",
            dict(n=16, a=-limit, b=limit, c=limit, peak=1000000, reserve=-1000000),
            (16, ("if", "<", -limit, limit, limit,
                  ("-", ("+", -7, ("*", 1000000, x)), ("*", ("+", x, 1), ("-", x, 2))),
                  ("-", -1000000, ("*", -4, x)))),
        ),
        (
            "single-slot",
            "sum((x+bonus if a*x*x + b*x + c <= 0 else "
            "(cost-x if d*x*x + e*x + f >= 0 else -1)) * (x+3) for x in range(n))",
            dict(n=20, a=1, b=-18, c=81, d=0, e=1, f=-9, bonus=31, cost=24),
            (20, ("*", ("if", "<=", 1, -18, 81, ("+", x, 31),
                        ("if", ">=", 0, 1, -9, ("-", 24, x), -1)), ("+", x, 3))),
        ),
        (
            "end-fees",
            "sum(((first_fee - x if p*x*x + q*x + r > 0 else x - last_fee) "
            "if a*x*x + b*x + c == 0 else 2*x + offset) for x in range(n))",
            dict(n=31, a=1, b=-30, c=0, p=0, q=-1, r=15, first_fee=70, last_fee=4, offset=-9),
            (31, ("if", "==", 1, -30, 0,
                  ("if", ">", 0, -1, 15, ("-", 70, x), ("-", x, 4)),
                  ("+", ("*", 2, x), -9))),
        ),
        (
            "wear-credit",
            "sum((x*x*x*x if a*x*x + b*x + c != 0 else -1) * "
            "(((x+2)*(x-2))*((x+2)*(x-2))) for x in range(n))",
            dict(n=horizon, a=-3, b=24, c=-45),
            (horizon, ("*", ("if", "!=", -3, 24, -45, quartic, -1), ("*", paired, paired))),
        ),
        (
            "last-shift",
            "sum(cost - (x + -2 if a*x*x + b*x + c >= 0 else 3*x - span) "
            "- charge for x in range(n))",
            dict(n=horizon, a=-1, b=2*last, c=-(last*last), cost=40, span=14, charge=-12),
            (horizon, ("-", ("-", 40, ("if", ">=", -1, 2*last, -(last*last),
                                       ("+", x, -2), ("-", ("*", 3, x), 14))), -12)),
        ),
        (
            "shift-bonus",
            "sum((load if a*x*x + b*x + c > 0 else 0) * "
            "(x - fee if d*x*x + e*x + f != 0 else -2) + 7 for x in range(n))",
            dict(n=14, a=-1, b=13, c=-30, d=4, e=-40, f=100, load=11, fee=7),
            (14, ("+", ("*", ("if", ">", -1, 13, -30, 11, 0),
                        ("if", "!=", 4, -40, 100, ("-", x, 7), -2)), 7)),
        ),
        (
            "empty-order",
            "sum((base - x - (x - step) if p*x*x + q*x + r == 0 else -1000000) * "
            "((4 if a*x*x + b*x + c <= 0 else rate) - -3) + 0*x for x in range(n))",
            dict(n=0, p=0, q=0, r=0, a=4, b=-20, c=25, base=9, step=2, rate=5),
            (0, ("+", ("*", ("if", "==", 0, 0, 0, ("-", ("-", 9, x), ("-", x, 2)), -1000000),
                       ("-", ("if", "<=", 4, -20, 25, 4, 5), -3)), ("*", 0, x))),
        ),
    )
