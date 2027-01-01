"""Handwritten range sums and their exact unsimplified representations."""


def cases():
    v0, v1, v2, v3, v4 = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    return (
        (
            "suffix",
            "sum(waitfor for waitfor in range(forlimit))",
            {"forlimit": 10**15},
            (((10**15,),), v0),
        ),
        (
            "prefix",
            "  sum  ( before-forward * for_rate  for   forward  in range ( before_n )"
            "   for  before   in  range( 2*forward + forPad ) )  ",
            {"for_rate": -7, "before_n": 37, "forPad": 3},
            (((37,), (3, 2)), ("-", v1, ("*", v0, -7))),
        ),
        (
            "fragments",
            "sum((forin + infor)*(rangefor - sumfor) for forin in range(5)"
            " for infor in range(forin+1) for rangefor in range(3*infor+forin+2))",
            {"sumfor": -4},
            (((5,), (1, 1), (2, 1, 3)), ("*", ("+", v0, v1), ("-", v2, -4))),
        ),
        (
            "doubled",
            "sum(forfor1--2*forfor+4 for forfor in range(for_for)"
            " for forfor1 in range(8*forfor+2))",
            {"for_for": 19},
            (((19,), (2, 8)), ("+", ("-", v1, ("*", -2, v0)), 4)),
        ),
        (
            "subtraction",
            "sum(a-b-c-(a-(b-c)) for a in range(3)"
            " for b in range(a) for c in range(b+a+1))",
            {},
            (
                ((3,), (0, 1), (1, 1, 1)),
                ("-", ("-", ("-", v0, v1), v2), ("-", v0, ("-", v1, v2))),
            ),
        ),
        (
            "empty",
            "sum(((-1000000*-4)-(-0)+unit) for row in range(0))",
            {"unit": -1000000},
            (((0,),), ("+", ("-", ("*", -1000000, -4), 0), -1000000)),
        ),
        (
            "collect",
            "sum(d+b+a*c for a in range(big + 2)"
            " for b in range(4*a + 2 + 3*a + a) for c in range(8*b+1)"
            " for d in range(c+pad+2*a+3*b+4+c+6*a))",
            {"big": 10**15 - 2, "pad": 31},
            (
                ((10**15,), (2, 8), (1, 0, 8), (35, 8, 3, 2)),
                ("+", ("+", v3, v1), ("*", v0, v2)),
            ),
        ),
        (
            "fivefold",
            "sum( ((z) + -2)*a*b*c*d for a in range(4) for b in range(a+1)"
            " for c in range(b) for d in range(a+c) for z in range(d+2*b+1) )",
            {},
            (
                ((4,), (1, 1), (0, 0, 1), (0, 1, 0, 1), (1, 0, 2, 0, 1)),
                ("*", ("*", ("*", ("*", ("+", v4, -2), v0), v1), v2), v3),
            ),
        ),
    )
