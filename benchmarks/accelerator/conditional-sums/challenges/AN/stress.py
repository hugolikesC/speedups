"""Exact source and tree pairs for signed charges and reversals."""


def cases():
    h = 10**15
    bound = 10**30
    limit = 10**6
    last = h - 1
    start = h - 3
    fourth = ("*", ("*", ("*", "x", "x"), "x"), "x")
    return (
        (
            "void-batch",
            "sum(debit if a*x*x + b*x + c < 0 else credit for x in range(n))",
            dict(n=0, a=-bound, b=bound, c=0, debit=limit, credit=-limit),
            (0, ("if", "<", -bound, bound, 0, limit, -limit)),
        ),
        (
            "last-sale",
            "sum((x + fee) * (-1 if a*x*x + b*x + c == 0 else 1) for x in range(n))",
            dict(n=h, fee=17, a=1, b=-2*last, c=last*last),
            (h, ("*", ("+", "x", 17), ("if", "==", 1, -2*last, last*last, -1, 1))),
        ),
        (
            "narrow-credit",
            "sum((0 - unit*x if a*x*x + b*x + c > 0 else unit*x) - adjustment "
            "for x in range(n))",
            dict(n=h, a=-1, b=start+last, c=-start*last, unit=limit, adjustment=-limit),
            (h, ("-", ("if", ">", -1, start+last, -start*last,
                       ("-", 0, ("*", limit, "x")), ("*", limit, "x")), -limit)),
        ),
        (
            "double-reversal",
            "sum((rate + x*step) * (-1 if a*x*x + b*x + c <= 0 else 1) "
            "* (-1 if d*x*x + e*x + f >= 0 else 1) for x in range(n))",
            dict(n=16, rate=890, step=-17, a=1, b=-11, c=18, d=-1, e=18, f=-72),
            (16, ("*", ("*", ("+", 890, ("*", "x", -17)),
                        ("if", "<=", 1, -11, 18, -1, 1)),
                  ("if", ">=", -1, 18, -72, -1, 1))),
        ),
        (
            "price-exceptions",
            "sum(fee if a*x*x + b*x + c != 0 else -1 * (fee + x) "
            "if d*x*x + e*x + f < 0 else 0 for x in range(n))",
            dict(n=13, fee=41, a=1, b=-11, c=24, d=0, e=1, f=-5),
            (13, ("if", "!=", 1, -11, 24, 41,
                  ("if", "<", 0, 1, -5, ("*", -1, ("+", 41, "x")), 0))),
        ),
        (
            "fractional-cutoff",
            "sum(handling - (base - x*step) if a*x*x + b*x + c < 0 "
            "else handling + base - x*step for x in range(n))",
            dict(n=10, handling=5, base=300, step=7, a=4, b=-32, c=55),
            (10, ("if", "<", 4, -32, 55,
                  ("-", 5, ("-", 300, ("*", "x", 7))),
                  ("-", ("+", 5, 300), ("*", "x", 7)))),
        ),
        (
            "eighth-power",
            "sum((-1 if a*x*x + b*x + c >= 0 else 1) * (x*x*x*x - fee) "
            "* (x*x*x*x + fee) for x in range(n))",
            dict(n=h, fee=13, a=bound, b=-bound, c=-bound),
            (h, ("*", ("*", ("if", ">=", bound, -bound, -bound, -1, 1),
                        ("-", fourth, 13)), ("+", fourth, 13))),
        ),
        (
            "inactive-offset",
            "sum((debit if a*x*x + b*x + c > 0 else -1000000) - "
            "(x*rate if d*x*x + e*x + f != 0 else x + rate) * -1 for x in range(n))",
            dict(n=12, debit=limit, rate=-125, a=1, b=-1, c=0, d=0, e=0, f=0),
            (12, ("-", ("if", ">", 1, -1, 0, limit, -limit),
                  ("*", ("if", "!=", 0, 0, 0, ("*", "x", -125), ("+", "x", -125)), -1))),
        ),
    )
