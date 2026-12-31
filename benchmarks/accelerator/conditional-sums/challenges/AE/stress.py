"""Compact conditional sums with explicit, unsimplified expression trees."""


def cases():
    h = 10**15
    r = h - 1
    m = 10**30
    smaller = ("-", ("*", "x", "x"), 11)
    larger = ("+", ("*", "x", "x"), 11)
    return (
        (
            "last-credit",
            "sum((s*x+t if a*x*x+b*x+c==0 else t)-s for x in range(n))",
            {"n": h, "a": 1, "b": -2*r, "c": r*r, "s": 1000000, "t": -1000000},
            (h, ("-", ("if", "==", 1, -2*r, r*r,
                       ("+", ("*", 1000000, "x"), -1000000), -1000000), 1000000)),
        ),
        (
            "idle-bays",
            "sum(x--3 if A*x*x+B*x+C<=0 else -1000000*r for x in range(n))",
            {"n": 0, "A": -m, "B": m, "C": m, "r": -1000000},
            (0, ("if", "<=", -m, m, m, ("-", "x", -3), ("*", -1000000, -1000000))),
        ),
        (
            "peak-rate",
            "sum((p+x*2 if a*x*x+b*x+c<0 else q)*(r if d*x*x+e*x+f>=0 else -2) for x in range(n))",
            {"n": 19, "a": 1, "b": -11, "c": 24, "d": -1, "e": 14, "f": -40,
             "p": 7, "q": 4, "r": 3},
            (19, ("*", ("if", "<", 1, -11, 24, ("+", 7, ("*", "x", 2)), 4),
                        ("if", ">=", -1, 14, -40, 3, -2))),
        ),
        (
            "tiered-docks",
            "sum(A if a*x*x+b*x+c!=0 else B-x if d*x*x+e*x+f>0 else C+x for x in range(n))",
            {"n": 16, "a": 1, "b": -15, "c": 26, "d": 0, "e": -2, "f": 14,
             "A": 9, "B": 12, "C": 20},
            (16, ("if", "!=", 1, -15, 26, 9,
                  ("if", ">", 0, -2, 14, ("-", 12, "x"), ("+", 20, "x")))),
        ),
        (
            "grid-options",
            "sum((x*x-p)*(x*x-p)*(x*x+p)*(x*x+p) if a*x*x+b*x+c>=0 else q*-5+x for x in range(n))",
            {"n": h, "a": 1, "b": -8, "c": 15, "p": 11, "q": -8},
            (h, ("if", ">=", 1, -8, 15, ("*", ("*", ("*", smaller, smaller), larger), larger),
                 ("+", ("*", -8, -5), "x"))),
        ),
        (
            "staged-rate",
            "sum((X-x-N if A*x*x+B*x+C>0 else X-(x-N)) if a*x*x+b*x+c<=0 else x*-2--5 for x in range(n))",
            {"n": 10, "X": 30, "N": 4, "A": -1, "B": 6, "C": -5, "a": 1, "b": -9, "c": 8},
            (10, ("if", "<=", 1, -9, 8,
                  ("if", ">", -1, 6, -5, ("-", ("-", 30, "x"), 4), ("-", 30, ("-", "x", 4))),
                  ("-", ("*", "x", -2), -5))),
        ),
        (
            "window-rebate",
            "sum((x+-4 if u*x*x+v*x+w<0 else 7)-(x*-2 if u*x*x+v*x+w==0 else -3) for x in range(n))",
            {"n": h, "u": 1, "v": -h, "w": 0},
            (h, ("-", ("if", "<", 1, -h, 0, ("+", "x", -4), 7),
                       ("if", "==", 1, -h, 0, ("*", "x", -2), -3))),
        ),
        (
            "reserve",
            "sum((p--2)*(x-x)+(x+q if a*x*x+b*x+c<0 else r-(s if d*x*x+e*x+f==0 else t)) for x in range(n))",
            {"n": 17, "a": 1, "b": -20, "c": 96, "d": 0, "e": 0, "f": 0,
             "p": 6, "q": 70, "r": 30, "s": 4, "t": 11},
            (17, ("+", ("*", ("-", 6, -2), ("-", "x", "x")),
                  ("if", "<", 1, -20, 96, ("+", "x", 70),
                   ("-", 30, ("if", "==", 0, 0, 0, 4, 11))))),
        ),
    )
