"""Eight range expressions with hand-derived rows and unsimplified trees."""


def cases():
    a, b, c, d, e = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    shared = (
        "sum((span-a)*(span-b)+span for a in range(span+span) "
        "for b in range(a+span+2*a+span+1))"
    )
    return (
        (
            "negativeprice",
            "sum((charge*i+charge)*charge-charge for i in range(n+n+1))",
            {"charge": -7, "n": 4},
            (
                ((9,),),
                ("-", ("*", ("+", ("*", -7, a), -7), -7), -7),
            ),
        ),
        (
            "sharedspan",
            shared,
            {"span": 3},
            (
                ((6,), (7, 3)),
                ("+", ("*", ("-", 3, a), ("-", 3, b)), 3),
            ),
        ),
        (
            "fullconstant",
            "sum(credit*(a-b)-credit*(c-a)+credit for a in range(cap+cap) "
            "for b in range(cap+3*a+cap+5*a) for c in range(2*b+7*a+b+cap+a+cap))",
            {"cap": 500_000_000_000_000, "credit": -1_000_000},
            (
                ((10**15,), (10**15, 8), (10**15, 8, 3)),
                ("+", ("-", ("*", -1000000, ("-", a, b)), ("*", -1000000, ("-", c, a))), -1000000),
            ),
        ),
        (
            "sharedzero",
            shared,
            {"span": 0},
            (
                ((0,), (1, 3)),
                ("+", ("*", ("-", 0, a), ("-", 0, b)), 0),
            ),
        ),
        (
            "similarprefixes",
            "  sum  ( before*rate - rangeEnd*rate1 + (sumRow-in_row)*rate10 - rate"
            "   for  before  in  range ( n )  for rangeEnd in range(n+before)"
            " for sumRow   in range ( 2 * rangeEnd + n + 1 )"
            " for  in_row in   range (before+sumRow+rangeEnd)  )   ",
            {"rate": 2, "rate1": -3, "rate10": 5, "n": 4},
            (
                ((4,), (4, 1), (5, 0, 2), (0, 1, 1, 1)),
                ("-", ("+", ("-", ("*", a, 2), ("*", b, -3)), ("*", ("-", c, d), 5)), 2),
            ),
        ),
        (
            "densebound",
            "sum((a*b)*(c*d)*e for a in range(4) for b in range(a) "
            "for c in range(b+1) for d in range(a+2*c+3) "
            "for e in range(2*d+7*b+3*a+8*c+b+d+5*a+5*d+2))",
            {},
            (
                ((4,), (0, 1), (1, 0, 1), (3, 1, 0, 2), (2, 8, 8, 8, 8)),
                ("*", ("*", ("*", a, b), ("*", c, d)), e),
            ),
        ),
        (
            "signchain",
            "sum((i--2*-3)-(-7-j)--1000000+(-0) for i in range(2) for j in range(1+i))",
            {},
            (
                ((2,), (1, 1)),
                ("+", ("-", ("-", ("-", a, ("*", -2, -3)), ("-", -7, b)), -1000000), 0),
            ),
        ),
        (
            "paddedleaf",
            "sum (  ( ( ( unit ) ) )  for  settings  in range ( limit + 2 ) )".ljust(800),
            {"unit": 1000000, "limit": 0},
            (((2,),), 1000000),
        ),
    )
