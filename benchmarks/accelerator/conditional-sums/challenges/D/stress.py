"""Exact syntax trees for pricing and scheduling rules nested on success."""


def _deep():
    # The outermost rule handles position 0. A match in the final rule
    # reaches arithmetic at depth 24. All 64 parameter names are in use.
    source = (
        "sum(((((((("
        "((((((("
        "((((((("
        "2*x - 9 if a20*x*x + b20*x + c20 > 0 else -21)"
        " if a19*x*x + b19*x + c19 > 0 else -20)"
        " if a18*x*x + b18*x + c18 > 0 else -19)"
        " if a17*x*x + b17*x + c17 > 0 else -18)"
        " if a16*x*x + b16*x + c16 > 0 else -17)"
        " if a15*x*x + b15*x + c15 > 0 else -16)"
        " if a14*x*x + b14*x + c14 > 0 else -15)"
        " if a13*x*x + b13*x + c13 > 0 else -14)"
        " if a12*x*x + b12*x + c12 > 0 else -13)"
        " if a11*x*x + b11*x + c11 > 0 else -12)"
        " if a10*x*x + b10*x + c10 > 0 else -11)"
        " if a9*x*x + b9*x + c9 > 0 else -10)"
        " if a8*x*x + b8*x + c8 > 0 else -9)"
        " if a7*x*x + b7*x + c7 > 0 else -8)"
        " if a6*x*x + b6*x + c6 > 0 else -7)"
        " if a5*x*x + b5*x + c5 > 0 else -6)"
        " if a4*x*x + b4*x + c4 > 0 else -5)"
        " if a3*x*x + b3*x + c3 > 0 else -4)"
        " if a2*x*x + b2*x + c2 > 0 else -3)"
        " if a1*x*x + b1*x + c1 > 0 else -2)"
        " if a0*x*x + b0*x + c0 > 0 else -1) for x in range(n))"
    )
    params = {"n": 25}
    tree = ("-", ("*", 2, "x"), 9)
    for i in range(20, -1, -1):
        params[f"a{i}"] = 1
        params[f"b{i}"] = -2 * i
        params[f"c{i}"] = i * i
        tree = ("if", ">", 1, -2 * i, i * i, tree, -i - 1)
    return "stages", source, params, (25, tree)


def cases():
    limit = 10**30
    horizon = 10**15
    r = horizon - 3
    square = ("*", "x", "x")
    return (
        (
            "closed",
            "sum(((-12 if u*x*x + v*x + w < 0 else credit) "
            "if a*x*x + b*x + c >= 0 else 0) for x in range(n))",
            dict(n=0, u=0, v=-3, w=6, credit=-1000000, a=-1, b=4, c=0),
            (0, ("if", ">=", -1, 4, 0, ("if", "<", 0, -3, 6, -12, -1000000), 0)),
        ),
        (
            "last-slot",
            "sum(((bonus*x + fee if A1*x*x + B1*x + C1 == 0 else x - -1) "
            "if A2*x*x + B2*x + C2 <= 0 else -17) for x in range(n))",
            dict(n=horizon, A1=1, B1=-2*r, C1=r*r, A2=1, B2=-2*r, C2=r*r-1,
                 bonus=1000000, fee=-1000000),
            (horizon, ("if", "<=", 1, -2*r, r*r-1,
                       ("if", "==", 1, -2*r, r*r,
                        ("+", ("*", 1000000, "x"), -1000000), ("-", "x", -1)), -17)),
        ),
        (
            "limits",
            "sum(((-1000000*x if a*x*x + b*x + c > 0 else 1000000) "
            "if d*x*x + e*x + f != 0 else base) for x in range(n))",
            dict(n=9, a=-(limit // 4), b=limit, c=0, d=-limit, e=limit, f=0, base=0),
            (9, ("if", "!=", -limit, limit, 0,
                 ("if", ">", -(limit // 4), limit, 0, ("*", -1000000, "x"), 1000000), 0)),
        ),
        (
            "power",
            "sum(x*x*(x*x) * ((x*x*x*x if cut_a*x*x + cut_b*x + cut_c != 0 else -2*x) "
            "if win_a*x*x + win_b*x + win_c < 0 else rate + x) for x in range(n))",
            dict(n=17, cut_a=0, cut_b=1, cut_c=-8, win_a=1, win_b=-16, win_c=39, rate=-12),
            (17, ("*", ("*", square, square),
                  ("if", "<", 1, -16, 39,
                   ("if", "!=", 0, 1, -8, ("*", ("*", square, "x"), "x"), ("*", -2, "x")),
                   ("+", -12, "x")))),
        ),
        (
            "reversal",
            "sum((((x - shift if a*x*x + b*x + c == 0 else shift - x) "
            "if u*x*x + v*x + w >= 0 else -5) if p*x*x + q*x + r > 0 else 11) "
            "for x in range(n))",
            dict(n=16, a=1, b=-14, c=49, u=0, v=-1, w=7, p=-1, q=14, r=-33, shift=10),
            (16, ("if", ">", -1, 14, -33,
                  ("if", ">=", 0, -1, 7,
                   ("if", "==", 1, -14, 49, ("-", "x", 10), ("-", 10, "x")), -5), 11)),
        ),
        (
            "fork",
            "sum(((x if a*x*x + b*x + c == 0 else 2) if p*x*x + q*x + r <= 0 "
            "else 7 if u*x*x + v*x + w < 0 else -1) for x in range(n))",
            dict(n=12, a=0, b=1, c=-4, p=1, q=-8, r=12, u=0, v=-1, w=8),
            (12, ("if", "<=", 1, -8, 12,
                  ("if", "==", 0, 1, -4, "x", 2), ("if", "<", 0, -1, 8, 7, -1))),
        ),
        (
            "rebate",
            "sum(base - ((cut - x * -2 if u*x*x + v*x + w >= 0 else 0) + (x - cut) "
            "if a*x*x + b*x + c != 0 else 3*base) for x in range(n))",
            dict(n=8, base=25, cut=0, u=0, v=0, w=0, a=1, b=-6, c=8),
            (8, ("-", 25, ("if", "!=", 1, -6, 8,
                           ("+", ("if", ">=", 0, 0, 0, ("-", 0, ("*", "x", -2)), 0),
                            ("-", "x", 0)), ("*", 3, 25)))),
        ),
        _deep(),
    )
