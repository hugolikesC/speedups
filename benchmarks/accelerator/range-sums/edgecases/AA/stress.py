"""Eight valid range sums with independently specified bound rows and trees."""


def cases():
    x, y, z, d, e = (("var", i) for i in range(5))

    # The closing subtraction adds the 24th level to the left branch.
    chain = x
    for literal in range(1, 23):
        chain = ("-", chain, literal)
    tail = ("+", ("*", y, 23), ("*", 24, y))
    tail = ("+", tail, ("*", 25, x))
    tail = ("+", tail, ("*", 26, y))
    tail = ("+", tail, 27)

    common = "for_in_sum_range" * 11
    upper, lower = common + "Z0", common + "z0"
    long_source = (
        f"sum ( ( {upper} ) - ({lower}) for {upper} in range(8) "
        f"for {lower} in range(2) )"
    ).center(800)

    return (
        (
            "signedzero",
            "sum(-7--2--0 for i in range(0))",
            {},
            (((0,),), ("-", ("-", -7, -2), 0)),
        ),
        (
            "precedence",
            "sum(x--1000000*-2+-3*x for x in range(size))",
            {"size": 10**12},
            (((10**12,),), ("+", ("-", x, ("*", -1000000, -2)), ("*", -3, x))),
        ),
        (
            "nested",
            "sum((i--4)*(j-(-6--3))--8 for i in range(3) for j in range(2*i+1))",
            {},
            (
                ((3,), (1, 2)),
                ("-", ("*", ("-", x, -4), ("-", y, ("-", -6, -3))), -8),
            ),
        ),
        (
            "spaced",
            "  sum  (  gain - -5*( -1 + offset ) - ( k - -9 )   for   k   in  range ( 2 )  )   ",
            {"gain": -1000000, "offset": 1000000},
            (
                ((2,),),
                ("-", ("-", -1000000, ("*", -5, ("+", -1, 1000000))), ("-", x, -9)),
            ),
        ),
        (
            "keywords",
            "sum((for2+in_for)*range1-sum_2 for for2 in range(limit) "
            "for in_for in range(for2) for range1 in range(3*in_for + 1 + for2))",
            {"limit": 12, "sum_2": 0},
            (
                ((12,), (0, 1), (1, 1, 3)),
                ("-", ("*", ("+", x, y), z), 0),
            ),
        ),
        (
            "columns",
            "sum(a*b*(c*(d*e)) for a in range(4) for b in range(a) "
            "for c in range(3*a+base+5*a+2) for d in range(7+b+c+2*b) "
            "for e in range(3*d+c+3*a+1000000000000000+5*d+0))",
            {"base": 4},
            (
                ((4,), (0, 1), (6, 8, 0), (7, 0, 3, 1), (10**15, 3, 0, 1, 8)),
                ("*", ("*", x, y), ("*", z, ("*", d, e))),
            ),
        ),
        (
            "chain",
            "sum(x-1-2-3-4-5-6-7-8-9-10-11-12-13-14-15-16-17-18-19-20-21-22"
            "-(y*23+24*y+25*x+26*y+27) for x in range(5) for y in range(x+1))",
            {},
            (((5,), (1, 1)), ("-", chain, tail)),
        ),
        (
            "prefix",
            long_source,
            {},
            (((8,), (2, 0)), ("-", x, y)),
        ),
    )
