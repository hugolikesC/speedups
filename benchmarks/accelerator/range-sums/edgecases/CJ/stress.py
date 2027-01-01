"""Handwritten reader expectations for grouped products and affine stops."""


def cases():
    a, b, c, d, e = (("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4))
    first, second, third = ("-", a, 1), ("+", b, 2), ("-", c, -3)
    return (
        (
            "paired",
            "sum((tile + 1) * (2 - tile) for tile in range(6))",
            {},
            (((6,),), ("*", ("+", a, 1), ("-", 2, a))),
        ),
        (
            "embedded",
            "sum(((run+1)*(run2-2)+fee)*(run-(run2-1)) "
            "for run in range(n) for run2 in range(run+2))",
            {"n": 23, "fee": -6},
            (
                ((23,), (2, 1)),
                ("*", ("+", ("*", ("+", a, 1), ("-", b, 2)), -6),
                 ("-", a, ("-", b, 1))),
            ),
        ),
        (
            "association",
            "sum((a-1)*(b+2)*(c--3) - (a-1)*((b+2)*(c--3)) "
            "for a in range(2) for b in range(2*a+1) "
            "for c in range(3*b+2*a+1+a))",
            {},
            (
                ((2,), (1, 2), (1, 3, 3)),
                ("-", ("*", ("*", first, second), third),
                 ("*", first, ("*", second, third))),
            ),
        ),
        (
            "ledger",
            "sum(base - (a - b) * (c + 1) - (a + c) * (b - 4) "
            "for a in range(6) for b in range(4+a) for c in range(b+a+1))",
            {"base": -1000000},
            (
                ((6,), (4, 1), (1, 1, 1)),
                ("-", ("-", -1000000, ("*", ("-", a, b), ("+", c, 1))),
                 ("*", ("+", a, c), ("-", b, 4))),
            ),
        ),
        (
            "empty",
            "sum((weight) * ((d - d) + (-1000000)) + d * 1 for d in range(0))",
            {"weight": 0},
            (((0,),), ("+", ("*", 0, ("+", ("-", a, a), -1000000)), ("*", a, 1))),
        ),
        (
            "words",
            "  sum  ( ((sum_ix)) - before_in - rangefor  "
            "for  sum_ix  in range ( inrange )   for before_in in  range(sum_ix) "
            "for rangefor in range (2 * before_in + 3*sum_ix + 5*sum_ix + inrange) )  ",
            {"inrange": 29},
            (((29,), (0, 1), (29, 8, 2)), ("-", ("-", a, b), c)),
        ),
        (
            "sparse",
            "sum(-8*a + delta*(d-c) + b for a in range(rows+4) "
            "for b in range(9) for c in range(2*a+step+step) "
            "for d in range(6*c+3+2*c+step))",
            {"rows": 999999999999996, "step": 4, "delta": -17},
            (
                ((1000000000000000,), (9, 0), (8, 2, 0), (7, 0, 0, 8)),
                ("+", ("+", ("*", -8, a), ("*", -17, ("-", d, c))), b),
            ),
        ),
        (
            "capacity",
            "sum(((a+b)*(b-c))*((c+d)*((d-e)*(e+a))) "
            "for a in range(6) for b in range(a+1) for c in range(2*a+3*b+2) "
            "for d in range(2*c+b+2) for e in range(d+a+2*b+3*c+5))",
            {},
            (
                ((6,), (1, 1), (2, 2, 3), (2, 0, 1, 2), (5, 1, 2, 3, 1)),
                ("*", ("*", ("+", a, b), ("-", b, c)),
                 ("*", ("+", c, d), ("*", ("-", d, e), ("+", e, a)))),
            ),
        ),
    )
