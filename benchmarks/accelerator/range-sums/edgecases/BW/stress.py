"""Exact unsimplified trees for integer range totals."""


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))
    return (
        (
            "priority",
            "sum(scale+a*5-7*a+delta-a for a in range(count))",
            {"scale": -6, "delta": 3, "count": 10**15},
            (
                ((10**15,),),
                ("-", ("+", ("-", ("+", -6, ("*", a, 5)), ("*", 7, a)), 3), a),
            ),
        ),
        (
            "subtraction",
            "sum(i-(j+base*(i-1))-(-3-j) for i in range(4) for j in range(1+3*i))",
            {"base": 0},
            (
                ((4,), (1, 3)),
                ("-", ("-", a, ("+", b, ("*", 0, ("-", a, 1)))), ("-", -3, b)),
            ),
        ),
        (
            "products",
            "sum((u+v)*(w-2)*u-v*(w*(u+1)) for u in range(width) "
            "for v in range(u) for w in range(2*v+u+offset))",
            {"width": 0, "offset": 4},
            (
                ((0,), (0, 1), (4, 1, 2)),
                ("-", ("*", ("*", ("+", a, b), ("-", c, 2)), a),
                 ("*", b, ("*", c, ("+", a, 1)))),
            ),
        ),
        (
            "adjacent",
            "sum ( -1000000--4*x+-9*(x--1) for x in range (0+limit+0) )",
            {"limit": 27},
            (
                ((27,),),
                ("+", ("-", -1000000, ("*", -4, a)), ("*", -9, ("-", a, -1))),
            ),
        ),
        (
            "names",
            "  sum  ( (before + inrange)*(sum2 - for_in) + range_sum "
            "  for   before  in  range ( sum_limit )  for  inrange in range(before + 2) "
            "for sum2   in range ( 1 + inrange + before )   "
            "for for_in   in   range  (sum2+2*before)   )  ",
            {"sum_limit": 19, "range_sum": -1000000},
            (
                ((19,), (2, 1), (1, 1, 1), (0, 2, 0, 1)),
                ("+", ("*", ("+", a, b), ("-", c, d)), -1000000),
            ),
        ),
        (
            "columns",
            "sum((i-1)*(j+1)*k*m*n for i in range(8) for j in range(2) "
            "for k in range(j+5) for m in range(6*i+g+2*i) "
            "for n in range(3*m+4*k+i+g+7*i+5*m+4*k+g))",
            {"g": 500_000_000_000_000},
            (
                ((8,), (2, 0), (5, 0, 1), (500_000_000_000_000, 8, 0, 0),
                 (10**15, 8, 0, 8, 8)),
                ("*", ("*", ("*", ("*", ("-", a, 1), ("+", b, 1)), c), d), e),
            ),
        ),
        (
            "frozen",
            "sum(0*(p+7)-p*(q-2)+1000000 for slot in range(1000000000000000))".ljust(800),
            {"p": -7, "q": 2},
            (
                ((10**15,),),
                ("+", ("-", ("*", 0, ("+", -7, 7)), ("*", -7, ("-", 2, 2))), 1000000),
            ),
        ),
        (
            "leaf",
            "sum( ( (rate2) ) for Rate in range(12) for rate in range(2*Rate+1) "
            "for rate2 in range(Rate+1))",
            {},
            (((12,), (1, 2), (1, 1, 0)), c),
        ),
    )
