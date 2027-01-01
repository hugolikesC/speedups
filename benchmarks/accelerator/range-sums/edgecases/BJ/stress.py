"""Exact reader controls for empty ranges and single-point ranges."""


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))
    return (
        (
            "zeroleaf",
            "sum(((row)) for row in range(0))",
            {},
            (((0,),), a),
        ),
        (
            "namedzero",
            "sum(toll - (-9) * cursor for cursor in range( empty ))",
            {"toll": -8, "empty": 0},
            (((0,),), ("-", -8, ("*", -9, a))),
        ),
        (
            "interior",
            "sum((a-b)*(c+d) for a in range(n) for b in range(0)"
            " for c in range(b) for d in range(2*a+8*b+c+1))",
            {"n": 10**15},
            (
                ((10**15,), (0, 0), (0, 0, 1), (1, 2, 8, 1)),
                ("*", ("-", a, b), ("+", c, d)),
            ),
        ),
        (
            "singleton",
            "sum(j-i+0*k for i in range(1) for j in range(i) for k in range(1))",
            {},
            (((1,), (0, 1), (1, 0, 0)), ("+", ("-", b, a), ("*", 0, c))),
        ),
        (
            "unitbox",
            "sum((a+1)*(b+1)*((c+1)*(d+1)*(e+1)) for a in range(1)"
            " for b in range(a+1) for c in range(a+b+1)"
            " for d in range(one) for e in range(1))",
            {"one": 1},
            (
                ((1,), (1, 1), (1, 1, 1), (1, 0, 0, 0), (1, 0, 0, 0, 0)),
                (
                    "*",
                    ("*", ("+", a, 1), ("+", b, 1)),
                    ("*", ("*", ("+", c, 1), ("+", d, 1)), ("+", e, 1)),
                ),
            ),
        ),
        (
            "wordparts",
            "   sum ( ( before + sum_in ) * -3    for   before   in   range ( end )"
            "   for  sum_in  in  range ( 3*before + inrange + 5 * before ) )  ",
            {"end": 7, "inrange": 2},
            (((7,), (2, 8)), ("*", ("+", a, b), -3)),
        ),
        (
            "finalzero",
            "sum((a-b)*(c-d)*(e- -2) for a in range(1000000000000000)"
            " for b in range(1) for c in range(a+b+5)"
            " for d in range(3*c+2*a+b+4*c+pad) for e in range(void))",
            {"pad": 13, "void": 0},
            (
                ((10**15,), (1, 0), (5, 1, 1), (13, 2, 1, 7), (0, 0, 0, 0, 0)),
                ("*", ("*", ("-", a, b), ("-", c, d)), ("-", e, -2)),
            ),
        ),
        (
            "precedence",
            "sum((r--1000000)*(s*(unit- -1))-(r-s-t) for r in range(base+2)"
            " for s in range(3*r+5*r+2) for t in range(3+2*s+r+gap+6*s))",
            {"base": 5, "unit": 0, "gap": 10**15 - 3},
            (
                ((7,), (2, 8), (10**15, 1, 8)),
                ("-", ("*", ("-", a, -1000000), ("*", b, ("-", 0, -1))), ("-", ("-", a, b), c)),
            ),
        ),
    )
