"""Hand-written reader controls for call spacing and token boundaries."""


def cases():
    a = ("var", 0)
    b = ("var", 1)
    c = ("var", 2)
    d = ("var", 3)
    e = ("var", 4)
    twins = (
        ((10**15,), (1, 3), (6, 4, 2)),
        ("*", ("-", a, ("-", b, c)), -3),
    )
    # Both long spaces are internal, so stripping the ends cannot remove them.
    prefix = "sum".ljust(400) + "( (-1000000)  for batch in range"
    suffix = "( 1000000000000000 ) )"
    return (
        (
            "outergap",
            "  sum      (slot for slot in range(12))    ",
            {},
            (((12,),), a),
        ),
        (
            "innergap",
            "sum((rate- -2) * i for  i  in     range      (  edge + 1    )      )",
            {"rate": -3, "edge": 0},
            (((1,),), ("*", ("-", -3, -2), a)),
        ),
        (
            "staggered",
            "   sum   (  ( r - (s - t) ) * -3    for  r    in  range ( n ) "
            "for s in range       ( 1 + 2 * r + r  )   "
            "for  t   in  range  ( s + pad + 4*r + s  )   )   ",
            {"n": 10**15, "pad": 6},
            twins,
        ),
        (
            "compact",
            "sum((r-(s-t))*-3 for r in range(n) for s in range(1+2*r+r) "
            "for t in range(s+pad+4*r+s))",
            {"n": 10**15, "pad": 6},
            twins,
        ),
        (
            "longgaps",
            prefix.ljust(800 - len(suffix)) + suffix,
            {},
            (((10**15,),), -1000000),
        ),
        (
            "wordedges",
            "sum((summary-range2)+forIndex*in_range for forIndex in range(upper) "
            "for in_range in range(forIndex+lower) for summary in range(in_range+forIndex) "
            "for range2 in range(7*summary+summary+in_range+2))",
            {"upper": 17, "lower": 2},
            (
                ((17,), (2, 1), (0, 1, 1), (2, 0, 1, 8)),
                ("+", ("-", c, d), ("*", a, b)),
            ),
        ),
        (
            "fivelevels",
            "sum ( x * y * (z * (u * v)) for x in range (p+p) for y in range(0) "
            "for z in range (4*x+3*y+y+4*x) for u in range(z) "
            "for v in range  (vv+2*y+u+x+2*z+6*y+7*u) )",
            {"p": 500000000000000, "vv": 11},
            (
                ((10**15,), (0, 0), (0, 8, 4), (0, 0, 0, 1), (11, 1, 8, 2, 8)),
                ("*", ("*", a, b), ("*", c, ("*", d, e))),
            ),
        ),
        (
            "subtractions",
            "sum(a-b--4*mark-0-(b-a) for a in range(3) for b in range(8*a+base+1))",
            {"base": 7, "mark": 0},
            (
                ((3,), (8, 8)),
                ("-", ("-", ("-", ("-", a, b), ("*", -4, 0)), 0), ("-", b, a)),
            ),
        ),
    )
