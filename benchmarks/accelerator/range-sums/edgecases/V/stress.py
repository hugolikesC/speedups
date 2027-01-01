"""Eight legal range sums with explicit offset rows and expression trees."""


def cases():
    a, b, c, d, e = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    before = "sum( w   - (  z - ( y  - x  ) )   for   x   in  range(1)   for   y  in range ( x + 2 )  for  z "
    after = "in   range ( 3 * y + x + 1 )   for w in  range   ( y + 2*z   )  )"
    return (
        (
            "outergaps",
            "    sum   (   (  (   tariff   ) )     for    binNo   in    range   (    lotCount    )    )   ",
            {"tariff": -1_000_000, "lotCount": 10**15},
            (((10**15,),), -1_000_000),
        ),
        (
            "minussigns",
            "sum (run -  -17* -2  -run *-5   for  run    in range ( 6  ) )",
            {},
            (((6,),), ("-", ("-", a, ("*", -17, -2)), ("*", a, -5))),
        ),
        (
            "busybound",
            "sum(  ( p+ q ) * (p - q)  for p  in    range(3 + bonus)    "
            "for   q    in    range  (  2  * p+ window  +  p + 5*   p + 4  ))",
            {"bonus": 4, "window": 9},
            (((7,), (13, 8)), ("*", ("+", a, b), ("-", a, b))),
        ),
        (
            "wordedges",
            "sum  (unitfor+in_box  *rangeIn  - sumItems     for unitfor  in range  (  sumspan  ) "
            "for    in_box in   range(unitfor   )  for rangeIn  in range( in_box +   2*unitfor +3 )    )",
            {"sumspan": 41, "sumItems": -5},
            (((41,), (0, 1), (3, 2, 1)), ("-", ("+", a, ("*", b, c)), -5)),
        ),
        (
            "zerorows",
            "sum(0*(top+rate)-bottom*0 for top in range(0) for mid in range(order) "
            "for row in range(top+1) for col in range(2*mid+row) "
            "for bottom in range(7+mid+3*col+top+mid))",
            {"order": 17, "rate": 0},
            (
                ((0,), (17, 0), (1, 1, 0), (0, 0, 2, 1), (7, 1, 2, 0, 3)),
                ("-", ("*", 0, ("+", a, 0)), ("*", e, 0)),
            ),
        ),
        (
            "tightchain",
            "sum((-3*a*b)*(c*(d*e))+fee--8 for a in range(ceiling) "
            "for b in range(1+a) for c in range(b+a+4) "
            "for d in range(a+c) for e in range(d+c+b+a))",
            {"ceiling": 9, "fee": 19},
            (
                ((9,), (1, 1), (4, 1, 1), (0, 1, 0, 1), (0, 1, 1, 1, 1)),
                ("-", ("+", ("*", ("*", ("*", -3, a), b), ("*", c, ("*", d, e))), 19), -8),
            ),
        ),
        (
            "ceiling",
            "sum( price * (r2 - (r20 - r2))  for r2 in range (big+ 1 + big + pad)   "
            "for r20 in range ( 4*r2+ 0 + 4*r2+big+big+2))",
            {"big": 499_999_999_999_999, "pad": 1, "price": -77},
            (((10**15,), (10**15, 8)), ("*", -77, ("-", a, ("-", b, a)))),
        ),
        (
            "longgap",
            before.ljust(800 - len(after)) + after,
            {},
            (((1,), (2, 1), (1, 1, 3), (0, 0, 1, 2)), ("-", d, ("-", c, ("-", b, a)))),
        ),
    )
