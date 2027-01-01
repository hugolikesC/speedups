"""Handwritten range-sum inputs with exact unsimplified output trees."""


def cases():
    a, b, c, d, e = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    return (
        (
            "minussplit",
            "sum(-1000000--999999*12-30 for item in range(1000000000000000))",
            {},
            (((1000000000000000,),), ("-", ("-", -1000000, ("*", -999999, 12)), 30)),
        ),
        (
            "zeroterm",
            "sum((j*-0--27)*(i+-304) for i in range(n) for j in range(2*i+19))",
            {"n": 0},
            (((0,), (19, 2)), ("*", ("-", ("*", b, 0), -27), ("+", a, -304))),
        ),
        (
            "factororder",
            "sum( -12*i*-345 - (-67 * (j - -89)) + fee "
            "for i in range(200) for j in range(i + 1))",
            {"fee": -1000000},
            (
                ((200,), (1, 1)),
                ("+", ("-", ("*", ("*", -12, a), -345), ("*", -67, ("-", b, -89))), -1000000),
            ),
        ),
        (
            "digitsuffix",
            "sum((in9--10001)*((range20)-(-101))-sum2*-37 "
            "for in9 in range(for2) for range20 in range(3*in9 + 101 + quota) "
            "for sum2 in range(7*range20 + 2*in9 + 4*in9 + 1))",
            {"for2": 7, "quota": 19},
            (((7,), (120, 3), (1, 6, 7)), ("-", ("*", ("-", a, -10001), ("-", b, -101)), ("*", c, -37))),
        ),
        (
            "spacing",
            "   sum   (  ((cost))    for   first2   in   range    (   outer   )  "
            "for   second3   in   range ( first2 )    "
            "for   third_4  in   range ( 17 + length + 8 * first2 )    )  ",
            {"cost": 0, "outer": 12345678901, "length": 999999999999983},
            (((12345678901,), (0, 1), (1000000000000000, 8, 0)), 0),
        ),
        (
            "columns",
            "sum(a-b-c-d for a in range(last) for b in range(5*a + 3*a + 7) "
            "for c in range(1 + extra + 3*b + 4 + a) "
            "for d in range(2*c + pad + a + 4*b + 3*c + 7*a + 6))",
            {"last": 13, "extra": 31, "pad": 75},
            (((13,), (7, 8), (36, 1, 3), (81, 8, 4, 5)), ("-", ("-", ("-", a, b), c), d)),
        ),
        (
            "rightgroups",
            "sum(a-(b-(c-d)) for a in range(ceiling) for b in range(a) "
            "for c in range(0) for d in range(1+8*c+six+b))",
            {"ceiling": 1000, "six": 6},
            (((1000,), (0, 1), (0, 0, 0), (7, 0, 1, 8)), ("-", a, ("-", b, ("-", c, d)))),
        ),
        (
            "fullwidth",
            "sum((left*right)*(mid*(back*front)) for left in range(n) for right in range(n) "
            "for mid in range(2*left+right+11) for back in range(7*right+2*mid+4) "
            "for front in range(8*back+7*mid+6*right+5*left+gap+1))",
            {"n": 123, "gap": 999999999999999},
            (
                ((123,), (123, 0), (11, 2, 1), (4, 0, 7, 2), (1000000000000000, 5, 6, 7, 8)),
                ("*", ("*", a, b), ("*", c, ("*", d, e))),
            ),
        ),
    )
