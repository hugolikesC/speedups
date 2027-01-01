"""Eight range totals with exact, unsimplified reference trees."""


def _chain(op, first, last):
    for number in range(1, last + 1):
        first = (op, first, number)
    return first


def cases():
    a, b, c, d, e = (("var", index) for index in range(5))
    # The four eight-leaf factors together have 32 leaves and 31 operators.
    fa, fb, fc, fd = (_chain("+", var, 7) for var in (a, b, c, d))
    return (
        (
            "chain",
            "sum(i-11-3 for i in range(17))",
            {},
            (((17,),), ("-", ("-", a, 11), 3)),
        ),
        (
            "grouped",
            "sum(i-(11-3) for i in range(17))",
            {},
            (((17,),), ("-", a, ("-", 11, 3))),
        ),
        (
            "signs",
            "  sum ( (origin - -7-rate--2)   for  origin  in  range ( count )  ) ",
            {"rate": -5, "count": 10**15},
            (((10**15,),), ("-", ("-", ("-", a, -7), -5), -2)),
        ),
        (
            "products",
            "sum(x-2*y+z-3*x*(y-1)-4 for x in range(8) for y in range(2*x+1) "
            "for z in range(y+3*x+2))",
            {},
            (
                ((8,), (1, 2), (2, 3, 1)),
                ("-", ("-", ("+", ("-", a, ("*", 2, b)), c),
                       ("*", ("*", 3, a), ("-", b, 1))), 4),
            ),
        ),
        (
            "depth",
            "sum(u-1-2-3-4-5-6-7-8-9-10-11-12-13-14-15-16-17-18-19-20-21-22-23 "
            "for u in range(1))",
            {},
            (((1,),), _chain("-", a, 23)),
        ),
        (
            "coefficients",
            "sum ( (before-before2) * (inside+rangeX) * sum_of "
            "for before in range(limit) for before2 in range(before + pad) "
            "for inside in range(3*before + 2*before2 + 5*before + pad + 1) "
            "for rangeX in range(inside) "
            "for sum_of in range(2*rangeX + 4*inside + before2 + 7 + before + 3*before2 + pad) )",
            {"limit": 1000, "pad": 4},
            (
                ((1000,), (4, 1), (5, 8, 2), (0, 0, 0, 1), (11, 1, 4, 4, 2)),
                ("*", ("*", ("-", a, b), ("+", c, d)), e),
            ),
        ),
        (
            "literal",
            "sum( ( ( -1000000 ) ) for r in range(0) for s in range(8*r))",
            {},
            (((0,), (0, 8)), -1000000),
        ),
        (
            "capacity",
            "sum((a+1+2+3+4+5+6+7)*(b+1+2+3+4+5+6+7)*"
            "(c+1+2+3+4+5+6+7)*(d+1+2+3+4+5+6+7) "
            "for a in range(2) for b in range(1+a) for c in range(4) "
            "for d in range(3*b+2*c))",
            {},
            (
                ((2,), (1, 1), (4, 0, 0), (0, 0, 3, 2)),
                ("*", ("*", ("*", fa, fb), fc), fd),
            ),
        ),
    )
