"""Eight fixed range totals and their unsimplified representations."""


def cases():
    a, b, c, d, e = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    return (
        (
            "subtraction",
            "sum(a-b-c-d-fee for a in range(orders) for b in range(a) "
            "for c in range(b+1) for d in range(a+c+2))",
            {"orders": 999999999999999, "fee": -9},
            (
                ((999999999999999,), (0, 1), (1, 0, 1), (2, 1, 0, 1)),
                ("-", ("-", ("-", ("-", a, b), c), d), -9),
            ),
        ),
        (
            "factorchain",
            "sum(batch * inner * offset * lane * bay for batch in range(upper) "
            "for inner in range(8 * batch + 4) for offset in range(inner + batch + batch) "
            "for lane in range(offset + 2*inner + 5 + batch) "
            "for bay in range(1 + 3*lane + 2*offset + inner + 4*batch + 5*lane))",
            {"upper": 1000000000000000},
            (
                ((1000000000000000,), (4, 8), (0, 2, 1), (5, 1, 2, 1), (1, 4, 1, 2, 8)),
                ("*", ("*", ("*", ("*", a, b), c), d), e),
            ),
        ),
        (
            "precedence",
            "sum(i - j*k + -3 - h*k + gain for i in range(width) for j in range(i+2) "
            "for k in range(j+gap+i+gap) for h in range(k+7*i+i+j))",
            {"width": 23, "gap": 4, "gain": 0},
            (
                ((23,), (2, 1), (8, 1, 1), (0, 8, 1, 1)),
                ("+", ("-", ("+", ("-", a, ("*", b, c)), -3), ("*", d, c)), 0),
            ),
        ),
        (
            "nestedfold",
            "sum(((run+1+2+3+4)*(end-3-2-1-0)) for run in range( 7 ) "
            "for end in range(2 * run + 5))",
            {},
            (
                ((7,), (5, 2)),
                ("*", ("+", ("+", ("+", ("+", a, 1), 2), 3), 4),
                      ("-", ("-", ("-", ("-", b, 3), 2), 1), 0)),
            ),
        ),
        (
            "signpair",
            "sum(rate*-1000000--2*line for line in range(base+limit+base))",
            {"rate": -1000000, "base": 400000000000000, "limit": 200000000000000},
            (
                ((1000000000000000,),),
                ("-", ("*", -1000000, -1000000), ("*", -2, a)),
            ),
        ),
        (
            "rightgroup",
            "sum(a-(b-(c-(d-fee))) for a in range(orders) for b in range(a) "
            "for c in range(b+1) for d in range(a+c+2))",
            {"orders": 999999999999999, "fee": -9},
            (
                ((999999999999999,), (0, 1), (1, 0, 1), (2, 1, 0, 1)),
                ("-", a, ("-", b, ("-", c, ("-", d, -9)))),
            ),
        ),
        (
            "keywords",
            "  sum  ( ( (sumfor) )  for   before  in   range  ( count )  "
            "for  inrange  in  range( before + count )   "
            "for sumfor   in  range ( 3*before + inrange + 7 * inrange + 5*before + extra ) )   ",
            {"count": 0, "extra": 1},
            (
                ((0,), (0, 1), (1, 8, 8)),
                c,
            ),
        ),
        (
            "missingcolumns",
            "sum(ix1*(cost-cost)+(total-total)*0 for ix in range(extent) "
            "for ix1 in range(1) for ix01 in range(2*ix+gap) "
            "for ix10 in range(ix1+1) for total in range(2*ix01+gap+7+shift))",
            {"cost": -27, "extent": 7, "gap": 4, "shift": 2},
            (
                ((7,), (1, 0), (4, 2, 0), (1, 0, 1, 0), (13, 0, 0, 2, 0)),
                ("+", ("*", b, ("-", -27, -27)), ("*", ("-", e, e), 0)),
            ),
        ),
    )
