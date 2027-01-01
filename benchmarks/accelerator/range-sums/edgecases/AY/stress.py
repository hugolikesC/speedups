"""Eight fixed range sums with exact, unsimplified reader outputs."""


def cases():
    i, j, k, m, t = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    left = ("*", ("*", i, i), i)
    right = ("*", i, ("*", i, i))
    spaced = (
        "   sum   (   (P - -1)   *  (z + -5)    for   x   in   range  ( 10 ) "
        "  for  y    in range ( x  + 3 )    for   z  in   range  ( y + x + 2 )  )"
    )
    return (
        (
            "casepair",
            "sum(A-a+Z-z for A in range(N) for a in range(n+2*A))",
            {"N": 4, "n": 11, "Z": -7, "z": 13},
            (((4,), (11, 2)), ("-", ("+", ("-", i, j), -7), 13)),
        ),
        (
            "nearwords",
            " sum ( SUM * (Range - For) + IN for For in range (Range) for IN in range( For + 2 ) ) ",
            {"SUM": -3, "Range": 7},
            (((7,), (2, 1)), ("+", ("*", -3, ("-", 7, i)), j)),
        ),
        (
            "eightspellings",
            "sum((abc - Abc) * (aBc + ABc) - ABC * abC"
            " for abc in range(AbC) for Abc in range(abc)"
            " for aBc in range(Abc + 2*abc + 1)"
            " for ABc in range(3*aBc + abc + 4*Abc)"
            " for ABC in range(2*ABc + aBC + 5*abc + Abc + 2*aBc + 3*abc))",
            {"AbC": 9, "aBC": 17, "abC": -11},
            (
                ((9,), (0, 1), (1, 2, 1), (0, 1, 4, 3), (17, 8, 1, 2, 2)),
                ("-", ("*", ("-", i, j), ("+", k, m)), ("*", t, -11)),
            ),
        ),
        (
            "embedded",
            "sum(beforeIn*-3+beforein--4*sumRange_2"
            " for beforein in range(sumrange_2) for sumRange_2 in range(1+beforein))",
            {"beforeIn": 8, "sumrange_2": 13},
            (((13,), (1, 1)), ("-", ("+", ("*", 8, -3), i), ("*", -4, j))),
        ),
        (
            "empty",
            "sum(((-1000000)) for ONLY in range(0))",
            {},
            (((0,),), -1000000),
        ),
        (
            "grouping",
            "sum((x*x*x)*(x*(x*x))*(x*x*x) for x in range(1000000000000000))",
            {},
            (((1000000000000000,),), ("*", ("*", left, right), left)),
        ),
        (
            "sparse",
            "sum(-0 - (a - (b - c)) + d * 0 for a in range(limit)"
            " for b in range(3) for c in range(8*b)"
            " for d in range(2 + c + 7*c + offset + 6*a))",
            {"limit": 12, "offset": 999999999999998},
            (
                ((12,), (3, 0), (0, 0, 8), (1000000000000000, 6, 0, 8)),
                ("+", ("-", 0, ("-", i, ("-", j, k))), ("*", m, 0)),
            ),
        ),
        (
            "spacing",
            spaced.ljust(800),
            {"P": -1},
            (((10,), (3, 1), (2, 1, 1)), ("*", ("-", -1, -1), ("+", k, -5))),
        ),
    )
