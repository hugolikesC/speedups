"""Eight valid range sums with their exact unsimplified representations."""


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))

    # Eight copies of a four-leaf product make a 63-node expression.
    unit = "((i+1)*(j-k))"
    wide = (f"(({unit}+{unit})-({unit}-{unit}))"
            f"+(({unit}-{unit})-({unit}+{unit}))")
    product = ("*", ("+", a, 1), ("-", b, c))
    plus = ("+", product, product)
    minus = ("-", product, product)

    chain = ("-", a, b)
    for literal in range(1, 23):
        chain = ("-", chain, literal)

    stem = "for_inside_range_" * 15
    index, parameter = stem + "i", stem + "v"
    long_source = f"sum({index}-{parameter} for {index} in range(3))".rjust(800)

    return (
        (
            "columns",
            "sum(a*b*c*d*e for a in range(1000000000000000)"
            " for b in range(3*a + 1 + 5*a) for c in range(2*b+4+a+b)"
            " for d in range(8*c+a+2*b+pad)"
            " for e in range(3*d+7*c+5*a+base+b+5*d+a+3*b+4))",
            {"pad": 0, "base": 21},
            (
                ((10**15,), (1, 8), (4, 1, 3), (0, 1, 2, 8), (25, 6, 4, 7, 8)),
                ("*", ("*", ("*", ("*", a, b), c), d), e),
            ),
        ),
        (
            "sparse",
            "sum((t-p)*(s-r*q)-(t-(q-p)) for p in range(0) for q in range(p)"
            " for r in range(L) for s in range(8*p) for t in range(r+3))",
            {"L": 31},
            (
                ((0,), (0, 1), (31, 0, 0), (0, 8, 0, 0), (3, 0, 0, 1, 0)),
                ("-", ("*", ("-", e, a), ("-", d, ("*", c, b))),
                 ("-", e, ("-", b, a))),
            ),
        ),
        (
            "keywords",
            "   sum  ( (((rangein))+ for2) - ((forest + in_range) * sum32) + sums  "
            "for   forest   in  range ( inrange )   "
            "for  for2 in   range( forest + 2 )  "
            "for in_range  in  range ( for2+forSum ) "
            "for sum32 in  range ( 3 * forest + in_range )  "
            "for rangein in range ( sum32 + in_range + for2 + forest ))  ",
            {"inrange": 4, "forSum": 1, "sums": -1000000},
            (
                ((4,), (2, 1), (1, 0, 1), (0, 3, 0, 1), (0, 1, 1, 1, 1)),
                ("+", ("-", ("+", e, b), ("*", ("+", a, c), d)), -1000000),
            ),
        ),
        (
            "association",
            "sum(A*(B*(C*(D*(E--1))))*-1 for A in range(9) for B in range(2*A)"
            " for C in range(2*B) for D in range(2*C) for E in range(2*D))",
            {},
            (
                ((9,), (0, 2), (0, 0, 2), (0, 0, 0, 2), (0, 0, 0, 0, 2)),
                ("*", ("*", a, ("*", b, ("*", c, ("*", d, ("-", e, -1))))), -1),
            ),
        ),
        (
            "signs",
            "sum(-1000000*-2--3 - -0*weight + (X+W)*(Y-(Z + -4))"
            " for X in range(3) for Y in range(1)"
            " for Z in range(X+3*Y) for W in range(Y+Z+2))",
            {"weight": 1000000},
            (
                ((3,), (1, 0), (0, 1, 3), (2, 0, 1, 1)),
                ("+", ("-", ("-", ("*", -1000000, -2), -3), ("*", 0, 1000000)),
                 ("*", ("+", a, d), ("-", b, ("+", c, -4)))),
            ),
        ),
        (
            "width",
            f"sum({wide} for i in range(2) for j in range(2) for k in range(i+j))",
            {},
            (
                ((2,), (2, 0), (0, 1, 1)),
                ("+", ("-", plus, minus), ("-", minus, plus)),
            ),
        ),
        (
            "depth",
            "sum(x-y-1-2-3-4-5-6-7-8-9-10-11-12-13-14-15-16-17-18-19-20-21-22"
            " for x in range(999999999999999+one) for y in range(1*x+0))",
            {"one": 1},
            (((10**15,), (0, 1)), chain),
        ),
        (
            "length",
            long_source,
            {parameter: -6},
            (((3,),), ("-", a, -6)),
        ),
    )
