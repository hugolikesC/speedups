"""Repeated parameter names in prices, thresholds and nested alternatives."""


def cases():
    n = 10**15
    m = 10**6
    limit = 10**30
    root = n - 1
    x = "x"
    below = ("-", x, 3)
    above = ("+", x, 3)
    fourth_low = ("*", ("*", ("*", below, below), below), below)
    fourth_high = ("*", ("*", ("*", above, above), above), above)

    return (
        (
            "empty",
            "sum(rebate + rebate*x if scale*x*x + rebate*x + fee >= 0 "
            "else fee - rebate*fee for x in range(n))",
            {"n": 0, "scale": -1, "rebate": -m, "fee": m},
            (0, ("if", ">=", -1, -m, m,
                 ("+", -m, ("*", -m, x)), ("-", m, ("*", -m, m)))),
        ),
        (
            "last-slot",
            "sum((bonus*x + bonus if a*x*x + b*x + c == 0 else bonus - x) - "
            "(bonus if a*x*x + b*x + c < 0 else -7) for x in range(n))",
            {"a": -1, "n": n, "c": -(root*root), "bonus": 17, "b": 2*root},
            (n, ("-",
                 ("if", "==", -1, 2*root, -(root*root),
                  ("+", ("*", 17, x), 17), ("-", 17, x)),
                 ("if", "<", -1, 2*root, -(root*root), 17, -7))),
        ),
        (
            "swapped",
            "sum((a*x+b if a*x*x+b*x+c <= 0 else c*x-a) * "
            "(c-b if c*x*x+b*x+a > 0 else a*x-c) for x in range(n))",
            {"n": 19, "c": 3, "b": -7, "a": 2},
            (19, ("*",
                  ("if", "<=", 2, -7, 3, ("+", ("*", 2, x), -7), ("-", ("*", 3, x), 2)),
                  ("if", ">", 3, -7, 2, ("-", 3, -7), ("-", ("*", 2, x), 3)))),
        ),
        (
            "alternatives",
            "sum(rate if one*x*x + slope*x + intercept != 0 else "
            "rate*x if zero*x*x + one*x + fence <= 0 else rate - (x-rate) for x in range(n))",
            {"n": 40, "one": 1, "zero": 0, "slope": -10, "intercept": 21,
             "rate": -11, "fence": -4},
            (40, ("if", "!=", 1, -10, 21, -11,
                  ("if", "<=", 0, 1, -4, ("*", -11, x), ("-", -11, ("-", x, -11))))),
        ),
        (
            "limits",
            "sum((fee-credit*x if hi*x*x + lo*x + flat > 0 else credit+fee) + "
            "(fee*credit if lo*x*x + flat*x + hi >= 0 else credit-fee) for x in range(n))",
            {"n": n, "hi": limit, "lo": -limit, "flat": 0, "fee": m, "credit": -m},
            (n, ("+",
                 ("if", ">", limit, -limit, 0, ("-", m, ("*", -m, x)), ("+", -m, m)),
                 ("if", ">=", -limit, 0, limit, ("*", m, -m), ("-", -m, m)))),
        ),
        (
            "powers",
            "sum((x-step)*(x-step)*(x-step)*(x-step) * "
            "((x+step)*(x+step)*(x+step)*(x+step) if step*x*x + drift*x + fixed < 0 "
            "else step*(x - -2)) for x in range(n))",
            {"n": n, "step": 3, "drift": -18, "fixed": 15},
            (n, ("*", fourth_low,
                 ("if", "<", 3, -18, 15, fourth_high, ("*", 3, ("-", x, -2))))),
        ),
        (
            "siblings",
            "sum((fee2-fee_2-fee if fee*x*x + fee2*x + fee_2 == 0 "
            "else fee_2-(fee2-fee))*fee + fee2 - -1000000 for x in range(n))",
            {"fee2": -12, "fee_2": 32, "fee": 1, "n": 9},
            (9, ("-", ("+", ("*", ("if", "==", 1, -12, 32,
                                    ("-", ("-", -12, 32), 1),
                                    ("-", 32, ("-", -12, 1))), 1), -12), -m)),
        ),
        (
            "cascade",
            "sum(((unit + x*unit if slope*x*x + bend*x + inner < 0 else unit*unit) "
            "if slope*x*x + bend*x + outer <= 0 else unit-x) * "
            "(unit if slope*x*x + bend*x + inner != 0 else -1) for x in range(n))",
            {"n": 64, "slope": 1, "bend": -20, "inner": 96, "outer": 51, "unit": -3},
            (64, ("*",
                  ("if", "<=", 1, -20, 51,
                   ("if", "<", 1, -20, 96, ("+", -3, ("*", x, -3)), ("*", -3, -3)),
                   ("-", -3, x)),
                  ("if", "!=", 1, -20, 96, -3, -1))),
        ),
    )
