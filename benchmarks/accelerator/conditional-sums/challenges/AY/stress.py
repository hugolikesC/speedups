"""Eight conditional sums where subtraction and signed leaves interact."""


def cases():
    horizon = 10**15
    limit = 10**30
    last = horizon - 1
    low = horizon - 3
    high = horizon - 2
    square = ("*", "x", "x")
    return (
        (
            "empty",
            "sum(-1000000 - -1 if a*x*x + b*x + c < 0 else x--1000000 for x in range(n))",
            {"n": 0, "a": -limit, "b": limit, "c": 1},
            (0, ("if", "<", -limit, limit, 1,
                 ("-", -1000000, -1), ("-", "x", -1000000))),
        ),
        (
            "ledger",
            "sum(x--7-3*debit if a*x*x + b*x + c <= 0 else allowance - (-3 - x) for x in range(n))",
            {"n": 12, "a": -1, "b": 7, "c": -10, "debit": -1000000, "allowance": 1000000},
            (12, ("if", "<=", -1, 7, -10,
                  ("-", ("-", "x", -7), ("*", 3, -1000000)),
                  ("-", 1000000, ("-", -3, "x")))),
        ),
        (
            "tangent",
            "sum(-1*x*x - -13 if peak*x*x + slope*x + base == 0 else x - (x - -13) for x in range(n))",
            {"n": horizon, "peak": -1, "slope": 2 * last, "base": -(last * last)},
            (horizon, ("if", "==", -1, 2 * last, -(last * last),
                       ("-", ("*", ("*", -1, "x"), "x"), -13),
                       ("-", "x", ("-", "x", -13)))),
        ),
        (
            "adjacent",
            "sum(4-(-2 if a*x*x+b*x+c != 0 else -5*x)*(x--1) for x in range(n))",
            {"n": horizon, "a": 1, "b": -low - high, "c": low * high},
            (horizon, ("-", 4, ("*",
                                ("if", "!=", 1, -low - high, low * high, -2, ("*", -5, "x")),
                                ("-", "x", -1)))),
        ),
        (
            "tiers",
            "sum(-2 - x if a*x*x + b*x + c >= 0 else x - -7 if d*x*x + e*x + f > 0 else rate*-6 for x in range(n))",
            {"n": 15, "a": 1, "b": -14, "c": 33, "d": 0, "e": -2, "f": 15, "rate": -8},
            (15, ("if", ">=", 1, -14, 33, ("-", -2, "x"),
                  ("if", ">", 0, -2, 15, ("-", "x", -7), ("*", -8, -6)))),
        ),
        (
            "rebates",
            "sum((initial--3 if a*x*x + b*x + c < 0 else -17) - (x*-2 if d*x*x + e*x + f == 0 else 0 - -4) for x in range(n))",
            {"n": 17, "a": 1, "b": -8, "c": 14, "d": -2, "e": 15, "f": -28, "initial": -3},
            (17, ("-",
                  ("if", "<", 1, -8, 14, ("-", -3, -3), -17),
                  ("if", "==", -2, 15, -28, ("*", "x", -2), ("-", 0, -4)))),
        ),
        (
            "powers",
            "sum((x*x--4)*(x*x-4)*((-2*x-x*x)*(x*x--1)) if a*x*x + b*x + c <= 0 else 0 - -19 for x in range(n))",
            {"n": horizon, "a": -limit, "b": limit, "c": limit},
            (horizon, ("if", "<=", -limit, limit, limit,
                       ("*", ("*", ("-", square, -4), ("-", square, 4)),
                        ("*", ("-", ("*", -2, "x"), square), ("-", square, -1))),
                       ("-", 0, -19))),
        ),
        (
            "waiver",
            "sum(-9 - ((fee--2 if u*x*x + v*x + w != 0 else -8) if p*x*x + q*x + r > 0 else (x-2)*-6) for x in range(n))",
            {"n": 7, "p": -1, "q": 5, "r": -4, "u": 0, "v": 0, "w": 0, "fee": -1000000},
            (7, ("-", -9, ("if", ">", -1, 5, -4,
                           ("if", "!=", 0, 0, 0, ("-", -1000000, -2), -8),
                           ("*", ("-", "x", 2), -6)))),
        ),
    )
