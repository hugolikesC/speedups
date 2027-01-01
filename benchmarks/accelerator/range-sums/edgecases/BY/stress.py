"""Eight exact range-sum reader controls. No iteration over the ranges."""

def cases():
    a, b, c, d, e = (("var", i) for i in range(5))

    # Thirteen leaves in five levels, then nineteen left-associated subtractions.
    pair = ("+", a, a)
    four = ("+", pair, pair)
    eight = ("+", four, four)
    deep = ("+", eight, ("+", four, a))
    for _ in range(19):
        deep = ("-", deep, a)

    return (
        (
            "wovenstops",
            "sum(a + b*c - d*e for a in range(n) for b in range(3*a + 1) "
            "for c in range(b + 2 + 4*a) for d in range(c + 2*b + 3*a + pad) "
            "for e in range(2*d + a + 5*c + 3 + 4*b))",
            {"n": 23, "pad": 7},
            (((23,), (1, 3), (2, 4, 1), (7, 3, 2, 1), (3, 1, 4, 5, 2)),
             ("-", ("+", a, ("*", b, c)), ("*", d, e))),
        ),
        (
            "columngaps",
            "sum((p-r)*(t-q)+s for p in range(pages) for q in range(p) "
            "for r in range(2*p+gap) for s in range(3*q+1) for t in range(r+p+2*s))",
            {"pages": 13, "gap": 0},
            (((13,), (0, 1), (0, 2, 0), (1, 0, 3, 0), (0, 1, 0, 1, 2)),
             ("+", ("*", ("-", a, c), ("-", e, b)), d)),
        ),
        (
            "splitweights",
            "sum(k - j - i for i in range(block + 7 + spare) "
            "for j in range(3*i + 1 + i + 4*i) "
            "for k in range(5*j + 4*i + j + 4*i + 2*j + 9 + extra))",
            {"block": 999999999999990, "spare": 3, "extra": 999999999999991},
            (((10**15,), (1, 8), (10**15, 8, 8)), ("-", ("-", c, b), a)),
        ),
        (
            "nearwords",
            "   sum   ( ( before1 - before ) * ( inrange + sum_for_in )    "
            "for   before   in   range ( rangefor )   for   before1 in range ( before + 1 ) "
            "for inrange   in range( before1 + 2 * before )   "
            "for sum_for_in in   range ( 2 * inrange + before + before1 + 2 )  )   ",
            {"rangefor": 17},
            (((17,), (1, 1), (0, 2, 1), (2, 1, 1, 2)),
             ("*", ("-", b, a), ("+", c, d))),
        ),
        (
            "minustrail",
            "sum(-1000000*-2*j--3-(i--4)*rate for i in range(2) for j in range(3*i+2))",
            {"rate": -1000000},
            (((2,), (2, 3)),
             ("-", ("-", ("*", ("*", -1000000, -2), b), -3),
              ("*", ("-", a, -4), -1000000))),
        ),
        (
            "zerowidth",
            "sum((0*(z + fee) - -0)*(x + y) for x in range(5) "
            "for y in range(noneleft) for z in range(y + 3*x))",
            {"fee": -17, "noneleft": 0},
            (((5,), (0, 0), (0, 3, 1)),
             ("*", ("-", ("*", 0, ("+", c, -17)), 0), ("+", a, b))),
        ),
        (
            "degreeedge",
            "sum(a*b*(c*(d-e))*(e+1) for a in range(2) for b in range(3) "
            "for c in range(a+b) for d in range(limit) for e in range(d+c+a))",
            {"limit": 27},
            (((2,), (3, 0), (0, 1, 1), (27, 0, 0, 0), (0, 1, 0, 1, 1)),
             ("*", ("*", ("*", a, b), ("*", c, ("-", d, e))), ("+", e, 1))),
        ),
        (
            "fulltree",
            "sum((((i+i)+(i+i))+((i+i)+(i+i))) + (((i+i)+(i+i))+i)"
            "-i-i-i-i-i-i-i-i-i-i-i-i-i-i-i-i-i-i-i for i in range(1))",
            {},
            (((1,),), deep),
        ),
    )
