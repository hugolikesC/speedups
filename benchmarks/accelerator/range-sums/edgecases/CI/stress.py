"""Range totals with offsets between indexed terms and exact formula trees."""


def cases():
    a, b, c, d, e = ("var", 0), ("var", 1), ("var", 2), ("var", 3), ("var", 4)
    return (
        (
            "sandwich",
            "sum(i-j*k for i in range(n) for j in range(2*i+7+3*i) for k in range(j+offset+i))",
            {"n": 12, "offset": 4},
            (((12,), (7, 5), (4, 1, 1)), ("-", a, ("*", b, c))),
        ),
        (
            "scattered",
            "sum((p+z)*(q-r) for p in range(4) for q in range(1+p) "
            "for r in range(2*q + width + 3*p + 2 + q) for z in range(4*p+6+2*r+gap+q))",
            {"width": 8, "gap": 7},
            (((4,), (1, 1), (10, 3, 3), (13, 4, 1, 2)),
             ("*", ("+", a, d), ("-", b, c))),
        ),
        (
            "limit",
            "sum((-1000000)*span + start for start in range(1) "
            "for end in range(start+cap+17+7*start) for span in range(8*end+0+start))",
            {"cap": 999999999999983},
            (((1,), (1000000000000000, 8), (0, 1, 8)), ("+", ("*", -1000000, c), a)),
        ),
        (
            "holes",
            "sum(outer - (middle - other) + inner*last for outer in range(3) "
            "for middle in range(outer) for other in range(1) "
            "for inner in range(2*other + gap + outer) "
            "for last in range(3*inner + 0 + 2*middle + pad + 5*inner))",
            {"gap": 0, "pad": 9},
            (((3,), (0, 1), (1, 0, 0), (0, 1, 0, 2), (9, 0, 2, 0, 8)),
             ("+", ("-", a, ("-", b, c)), ("*", d, e))),
        ),
        (
            "identifiers",
            "  sum  ( (summer * range_for - -31) * before_in   for   range_for   in   range ( inlets ) "
            "for  before_in in range( range_for + suffix + 2 * range_for ) )  ",
            {"summer": -8, "inlets": 7, "suffix": 3},
            (((7,), (3, 3)), ("*", ("-", ("*", -8, a), -31), b)),
        ),
        (
            "zeros",
            "sum(0*(z-z)+(-0) for z in range(0))",
            {},
            (((0,),), ("+", ("*", 0, ("-", a, a)), 0)),
        ),
        (
            "associated",
            "sum(5 - i - j - k + i * j * k * -2 for i in range(2 + base + 4) "
            "for j in range(8 * i) for k in range(i + j))",
            {"base": 3},
            (((9,), (0, 8), (0, 1, 1)),
             ("+", ("-", ("-", ("-", 5, a), b), c), ("*", ("*", ("*", a, b), c), -2))),
        ),
        (
            "degree",
            "sum((a*b)*(c*(d*e)) for a in range(k) for b in range(1) "
            "for c in range(4*a+p+3*b) for d in range(c+middle+7*b) "
            "for e in range(d+4+c+4+b+4+a))",
            {"k": 11, "p": 3, "middle": 2},
            (((11,), (1, 0), (3, 4, 3), (2, 0, 7, 1), (12, 1, 1, 1, 1)),
             ("*", ("*", a, b), ("*", c, ("*", d, e)))),
        ),
    )
