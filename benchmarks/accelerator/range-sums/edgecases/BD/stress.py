"""Exact, unsimplified trees for grouped leaves and dependent ranges."""


def cases():
    v0, v1, v2, v3, v4 = (("var", i) for i in range(5))
    return (
        (
            "isolated",
            "  sum  ( (((  origin  )))   for  origin   in  range  ( 0 )  )  ",
            {},
            (((0,),), v0),
        ),
        (
            "wrappedzero",
            "sum((((-0))) * ((index2)) + ((offset)) for index2 in range(stop))",
            {"offset": -1000000, "stop": 10**15},
            (((10**15,),), ("+", ("*", 0, v0), -1000000)),
        ),
        (
            "paired",
            "sum ( (((x))-((x1)))*(((-3))+((gain)))"
            " for x in range(n) for x1 in range(2*x + 3 + x))",
            {"n": 5, "gain": -11},
            (((5,), (3, 3)), ("*", ("-", v0, v1), ("+", -3, -11))),
        ),
        (
            "productorder",
            "sum((a)*(b)*(a)-((b))*((b)*(a)) for a in range(3) for b in range(a+1))",
            {},
            (
                ((3,), (1, 1)),
                ("-", ("*", ("*", v0, v1), v0), ("*", v1, ("*", v1, v0))),
            ),
        ),
        (
            "keywords",
            "sum(forin-range_sum*inset+before for forin in range(sumCount)"
            " for range_sum in range(surplus+forin+2)"
            " for before in range(3*forin+range_sum+2*range_sum+1))",
            {"inset": -9, "sumCount": 31, "surplus": 11},
            (
                ((31,), (13, 1), (1, 3, 3)),
                ("+", ("-", v0, ("*", v1, -9)), v2),
            ),
        ),
        (
            "tightminus",
            "sum(k--5*-6-p--0 for k in range(1) for p in range(k))",
            {},
            (((1,), (0, 1)), ("-", ("-", ("-", v0, ("*", -5, -6)), v1), 0)),
        ),
        (
            "reordered",
            "sum((t)-((s)-(q))+(r)*(t) for q in range(n) for r in range(q)"
            " for s in range(q+r+q+7) for t in range(8*s+delta+5*q+r+3*q+delta))",
            {"n": 11, "delta": 500000000000000},
            (
                ((11,), (0, 1), (7, 2, 1), (10**15, 8, 1, 8)),
                ("+", ("-", v3, ("-", v2, v0)), ("*", v1, v3)),
            ),
        ),
        (
            "maxdegree",
            "sum((e)*(d)*(c)*(b)*(a) for a in range(2) for b in range(a+1)"
            " for c in range(4*b) for d in range(2+a+c+3*b)"
            " for e in range(d+2*c+3*b+a+4))",
            {},
            (
                ((2,), (1, 1), (0, 0, 4), (2, 1, 3, 1), (4, 1, 3, 2, 1)),
                ("*", ("*", ("*", ("*", v4, v3), v2), v1), v0),
            ),
        ),
    )
