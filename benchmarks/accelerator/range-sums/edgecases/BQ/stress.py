"""Fixed range-sum controls for coefficient limits and expression structure."""


def cases():
    a, b, c, d, e = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    return (
        (
            "eightfold",
            "sum(i*j for i in range(2) for j in range(8*i+1))",
            {},
            (((2,), (1, 8)), ("*", a, b)),
        ),
        (
            "scattered",
            "sum((rack - bin_no)*charge for rack in range(n) "
            "for bin_no in range(3*rack + pad + rack + 4*rack + 6))",
            {"charge": -9, "n": 10**12, "pad": 13},
            (((10**12,), (19, 8)), ("*", ("-", a, b), -9)),
        ),
        (
            "barecopies",
            "sum(t--2*slot for t in range(5) for slot in range(t+t+t+t+t+t+t+t))",
            {},
            (((5,), (0, 8)), ("-", a, ("*", -2, b))),
        ),
        (
            "twinlimits",
            "sum((bin2 + r) * (q - 1) for r in range(lead+1) for q in range(2+r) "
            "for bin2 in range(3*q+2*r+limit+5*q+6*r+7))",
            {"lead": 0, "limit": 999999999999993},
            (((1,), (2, 1), (10**15, 8, 8)), ("*", ("+", c, a), ("-", b, 1))),
        ),
        (
            "sparsecolumns",
            "sum(a*b*c*d*e for a in range(n) for b in range(8*a+2) for c in range(b) "
            "for d in range(1+8*c) for e in range(7*d+8*b+d))",
            {"n": 6},
            (
                ((6,), (2, 8), (0, 0, 1), (1, 0, 0, 8), (0, 0, 8, 0, 8)),
                ("*", ("*", ("*", ("*", a, b), c), d), e),
            ),
        ),
        (
            "tightnames",
            "  sum  ( (in_range - (before + fee))*-1   for  before in range (forecast) "
            "for   in_range   in  range( sum_in + before ) )  ",
            {"fee": -1000000, "forecast": 10**15, "sum_in": 0},
            (((10**15,), (0, 1)), ("*", ("-", b, ("+", a, -1000000)), -1)),
        ),
        (
            "emptyconstant",
            " sum ( ( ( -1000000 ) )  for   inline   in   range  ( 0 )  ) ",
            {},
            (((0,),), -1000000),
        ),
        (
            "offsets",
            "sum((p - q - (r - s)) * (cost + 0) for p in range(base+2) for q in range(p+1) "
            "for r in range(23) for s in range(2*q+skip+p+3))",
            {"base": 17, "cost": 0, "skip": 65},
            (
                ((19,), (1, 1), (23, 0, 0), (68, 1, 2, 0)),
                ("*", ("-", ("-", a, b), ("-", c, d)), ("+", 0, 0)),
            ),
        ),
    )
