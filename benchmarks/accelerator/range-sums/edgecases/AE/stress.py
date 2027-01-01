"""Hand-transcribed bounds and expression trees for range readers."""


def cases():
    a, b, c, d, e = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    return (
        (
            "ceiling",
            "sum(sample for sample in range(1000000000000000))",
            {},
            (((10**15,),), a),
        ),
        (
            "split",
            "sum ( offset + column * -2 for row in range (4294967297) "
            "for column in range(999999999999981 + 2*row + carry + 5*row + 2 + row) )",
            {"offset": -999999, "carry": 17},
            (((4294967297,), (10**15, 8)), ("+", -999999, ("*", b, -2))),
        ),
        (
            "empty",
            "sum(0 * (finish - start) - -1000000 for start in range(0) "
            "for finish in range(span))",
            {"span": 10**15},
            (((0,), (10**15, 0)), ("-", ("*", 0, ("-", b, a)), -1000000)),
        ),
        (
            "adjacent",
            "sum((x-y-z)*weight for x in range(leads+tail+11) "
            "for y in range(4294967296+x) for z in range(4*y+near+2*x+3))",
            {"leads": 500000000000000, "tail": 499999999999989,
             "weight": -17, "near": 999999999999996},
            (((10**15,), (4294967296, 1), (10**15 - 1, 2, 4)),
             ("*", ("-", ("-", a, b), c), -17)),
        ),
        (
            "embedded",
            "  sum  ( ((sum_in)) - ( before - inrange )  for  before  in  range ( forSize ) "
            "  for  inrange in range(before)  for sum_in in range ( inrange + before + 1 ) )  ",
            {"forSize": 44},
            (((44,), (0, 1), (1, 1, 1)), ("-", c, ("-", a, b))),
        ),
        (
            "precedence",
            "sum(-2*unit*x*(y+-3)-x*y+y for x in range(7) for y in range(2*x+1))",
            {"unit": 0},
            (((7,), (1, 2)),
             ("+", ("-", ("*", ("*", ("*", -2, 0), a), ("+", b, -3)), ("*", a, b)), b)),
        ),
        (
            "columns",
            "sum((a*b)*(c-d)*e*e for a in range(3) for b in range(2*a+4) "
            "for c in range(5) for d in range(7*b+c+1) "
            "for e in range(3*d+2*a+8*c+6+b+5*d))",
            {},
            (((3,), (4, 2), (5, 0, 0), (1, 0, 7, 1), (6, 2, 1, 8, 8)),
             ("*", ("*", ("*", ("*", a, b), ("-", c, d)), e), e)),
        ),
        (
            "prefixes",
            "sum((fee-(fee0-(fee01-fee1)))*(2-3*unit) for fee in range(2) "
            "for fee0 in range(fee+2) for fee01 in range(3*fee0+fee) "
            "for fee1 in range(8*fee+fee01+fee0))",
            {"unit": -1000000},
            (((2,), (2, 1), (0, 1, 3), (0, 8, 1, 1)),
             ("*", ("-", a, ("-", b, ("-", c, d))), ("-", 2, ("*", 3, -1000000)))),
        ),
    )
