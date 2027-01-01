"""Signed parameters and fixed, unsimplified range-sum trees."""


def cases():
    a, b, c, d, e = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    charge = "sum(unit * (row - shift) - fee for row in range(count + shift))"
    return (
        (
            "rebate",
            "sum(  (rebate)  for item in range ( orders ) )",
            {"orders": 1000000000000000, "rebate": -1000000},
            (((1000000000000000,),), -1000000),
        ),
        (
            "negativecharge",
            charge,
            {"count": 9, "unit": -17, "shift": -2, "fee": -5},
            (((7,),), ("-", ("*", -17, ("-", a, -2)), -5)),
        ),
        (
            "rebound",
            charge,
            {"count": 0, "unit": 17, "shift": 0, "fee": 1000000},
            (((0,),), ("-", ("*", 17, ("-", a, 0)), 1000000)),
        ),
        (
            "signchain",
            "sum((charge--4)*-2*slot-day-cap--1 for slot in range(4) "
            "for day in range(slot + 1))",
            {"charge": -4, "cap": -21},
            (
                ((4,), (1, 1)),
                ("-", ("-", ("-", ("*", ("*", ("-", -4, -4), -2), a), b), -21), -1),
            ),
        ),
        (
            "names",
            "  sum  ( (income - range_in) * (before + sum_rate)   "
            "for  before  in   range  ( intervals )  "
            "for   range_in in range ( before + 1 )  "
            "for income in range(4 * before + range_in + 2 + 4 * before) )  ",
            {"intervals": 7, "sum_rate": -9},
            (
                ((7,), (1, 1), (2, 8, 1)),
                ("*", ("-", c, b), ("+", a, -9)),
            ),
        ),
        (
            "fivefold",
            "sum(a*b*c*d*e for a in range(2) for b in range(a) "
            "for c in range(1+2*b) for d in range(2*a+gap+c+3*a) "
            "for e in range(8*d+1+3*b+c+5*b+gap))",
            {"gap": 999999999999999},
            (
                ((2,), (0, 1), (1, 0, 2), (999999999999999, 5, 0, 1),
                 (1000000000000000, 0, 8, 1, 8)),
                ("*", ("*", ("*", ("*", a, b), c), d), e),
            ),
        ),
        (
            "zerobranch",
            "sum(-0-(x-(y-z))*zero for x in range(size+pad) "
            "for y in range(x+size) for z in range(y+2*x+pad))",
            {"size": 13, "pad": 0, "zero": 0},
            (
                ((13,), (13, 1), (0, 2, 1)),
                ("-", 0, ("*", ("-", a, ("-", b, c)), 0)),
            ),
        ),
        (
            "twins",
            "sum((Rate+row1)*(row_1-Row) + row * Rate for row in range(weeks) "
            "for row1 in range(2*row+1) for row_1 in range(weeks + row1 + weeks) "
            "for Row in range(row_1+row+6*row1+1))",
            {"weeks": 12, "Rate": -1000000},
            (
                ((12,), (1, 2), (24, 0, 1), (1, 1, 6, 1)),
                ("+", ("*", ("+", -1000000, b), ("-", c, d)), ("*", a, -1000000)),
            ),
        ),
    )
