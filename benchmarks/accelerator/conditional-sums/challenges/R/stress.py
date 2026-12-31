"""Conditional charge formulas with distinct quadratic roots one unit apart."""


def cases():
    h = 10**15
    limit = 10**30
    m = 10**6
    scale = limit // 20
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    return (
        (
            "empty",
            "sum((credit - x if a*x*x + b*x + c <= 0 else -1000000) for x in range(n))",
            {"n": 0, "credit": m, "a": limit, "b": limit, "c": 0},
            (0, ("if", "<=", limit, limit, 0, ("-", m, "x"), -m)),
        ),
        (
            "both-ends",
            "sum((x*-3+fee if a*x*x+b*x+c>=0 else 7) for x in range(n))",
            {"n": 2, "fee": -m, "a": -limit, "b": limit, "c": 0},
            (2, ("if", ">=", -limit, limit, 0, ("+", ("*", "x", -3), -m), 7)),
        ),
        (
            "right-edge",
            "sum((x*x - rebate*x + -7 if a*x*x + b*x + c == 0 else 2 - x) for x in range(n))",
            {"n": h, "rebate": -m, "a": 1, "b": 1 - 2*h, "c": h*(h-1)},
            (h, ("if", "==", 1, 1 - 2*h, h*(h-1),
                 ("+", ("-", square, ("*", -m, "x")), -7), ("-", 2, "x"))),
        ),
        (
            "last-pair",
            "sum((x - fee) * (-2 if a*x*x + b*x + c != 0 else x*x + cap) for x in range(n))",
            {"n": h, "fee": -21, "cap": m, "a": -1, "b": 2*h-3, "c": -(h-2)*(h-1)},
            (h, ("*", ("-", "x", -21),
                 ("if", "!=", -1, 2*h-3, -(h-2)*(h-1), -2, ("+", square, m)))),
        ),
        (
            "open-gap",
            "sum(((x*x)*(x*x)*((x*x)*(x*x)) if a*x*x+b*x+c<0 else x-(x-9)) for x in range(n))",
            {"n": 19, "a": scale, "b": -9*scale, "c": limit},
            (19, ("if", "<", scale, -9*scale, limit, eighth, ("-", "x", ("-", "x", 9)))),
        ),
        (
            "overlap",
            "sum((x+8 if a*x*x+b*x+c<=0 else x-3)*(rate if d*x*x+e*x+f>=0 else -1) for x in range(n))",
            {"n": 14, "rate": 13, "a": 1, "b": -11, "c": 30,
             "d": -scale, "e": 9*scale, "f": -limit},
            (14, ("*", ("if", "<=", 1, -11, 30, ("+", "x", 8), ("-", "x", 3)),
                  ("if", ">=", -scale, 9*scale, -limit, 13, -1))),
        ),
        (
            "nested",
            "sum((x - -4 if a*x*x + b*x + c > 0 else low*x if d*x*x + e*x + f == 0 else high+x) for x in range(n))",
            {"n": 9, "low": -m, "high": m, "a": 1, "b": -5, "c": 6,
             "d": 1, "e": -7, "f": 12},
            (9, ("if", ">", 1, -5, 6, ("-", "x", -4),
                 ("if", "==", 1, -7, 12, ("*", -m, "x"), ("+", m, "x")))),
        ),
        (
            "half-slots",
            "sum((fee + x*(x-1) if a*x*x + b*x + c < 0 else -1) - (x - offset) for x in range(n))",
            {"n": h, "fee": m, "offset": -m, "a": 4, "b": -4*h, "c": limit-1},
            (h, ("-", ("if", "<", 4, -4*h, limit-1,
                       ("+", m, ("*", "x", ("-", "x", 1))), -1), ("-", "x", -m))),
        ),
    )
