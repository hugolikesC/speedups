"""Eight exact range-reader fixtures with hand-written trees."""


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))
    triple = ("*", ("*", a, a), a)
    return (
        (
            "suffix",
            "sum(index_in for index_in in range(in_limit))",
            {"in_limit": 10**15},
            (((10**15,),), a),
        ),
        (
            "binding",
            "sum((pin-in_pin)*pin_in for pin in range(window) "
            "for pin_in in range(2*pin + in_rows))",
            {"window": 6, "in_pin": -3, "in_rows": 4},
            (((6,), (4, 2)), ("*", ("-", a, -3), b)),
        ),
        (
            "embedded",
            "  sum ( (forin + inrange * inin) - sum_in  "
            "for  inrange  in   range ( init )  for forin in range( inrange + 1 ) "
            "for inin in range( 4 * forin + inrange + fin ) )  ",
            {"init": 3, "sum_in": 1_000_000, "fin": 5},
            (((3,), (1, 1), (5, 1, 4)), ("-", ("+", b, ("*", a, c)), 1_000_000)),
        ),
        (
            "prefixes",
            "sum(in1-in10-in10a+in10a_in for in1 in range(9) for in10 in range(in1) "
            "for in10a in range(1 + 7*in1 + in1) "
            "for in10a_in in range(in10 + 2*in10a))",
            {},
            (((9,), (0, 1), (1, 8, 0), (0, 0, 1, 2)),
             ("+", ("-", ("-", a, b), c), d)),
        ),
        (
            "columns",
            "sum((a+b)*(c-d)*e for a in range(large+2) for b in range(0) "
            "for c in range(8*b+3) for d in range(c+4*a+2*b+5) "
            "for e in range(3*d+q+c+5*d+7*a+2*c+1))",
            {"large": 999_999_999_999_998, "q": 4},
            (((10**15,), (0, 0), (3, 0, 8), (5, 4, 2, 1), (5, 7, 0, 3, 8)),
             ("*", ("*", ("+", a, b), ("-", c, d)), e)),
        ),
        (
            "signs",
            "sum( -1000000*-2--1 + scale*(term--3) for term in range ( 1 ) )",
            {"scale": -1_000_000},
            (((1,),), ("+", ("-", ("*", -1_000_000, -2), -1),
                       ("*", -1_000_000, ("-", a, -3)))),
        ),
        (
            "groups",
            "sum(((p - (q - r))) * (0 + (p * (q*r))) for p in range(3) "
            "for q in range(p) for r in range(q+p+1))",
            {},
            (((3,), (0, 1), (1, 1, 1)),
             ("*", ("-", a, ("-", b, c)), ("+", 0, ("*", a, ("*", b, c))))),
        ),
        (
            "degree",
            "sum((col*col*col)*(col*col*col)*(col*col*col)  for col in range(2))".rjust(800),
            {},
            (((2,),), ("*", ("*", triple, triple), triple)),
        ),
    )
