"""Eight exact syntax trees with conditionals in false alternatives."""


def cases():
    end = 10**15
    r = end - 2
    s = end - 1
    limit = 10**30
    square = ("*", "x", "x")
    cube = ("*", square, "x")

    return (
        (
            "deadline-root",
            "sum(7 if a*x*x + b*x + c < 0 else reward if d*x*x + e*x + f == 0 "
            "else x - cut for x in range(n))",
            dict(n=end, a=1, b=1-r, c=0, d=1, e=-2*r, f=r*r,
                 reward=1000000, cut=-1000000),
            (end, ("if", "<", 1, 1-r, 0, 7,
                   ("if", "==", 1, -2*r, r*r, 1000000, ("-", "x", -1000000)))),
        ),
        (
            "empty-bill",
            "sum(-5*x if p*x*x + q*x + r >= 0 else "
            "(rate + x if s*x*x + t*x + u != 0 else -7) * (x - -2) for x in range(n))",
            dict(n=0, p=-limit, q=limit, r=-limit, s=limit, t=-limit, u=0, rate=-1000000),
            (0, ("if", ">=", -limit, limit, -limit, ("*", -5, "x"),
                 ("*", ("if", "!=", limit, -limit, 0, ("+", -1000000, "x"), -7),
                  ("-", "x", -2)))),
        ),
        (
            "tier-chain",
            "sum(2*x+1 if a*x*x+b*x+c<0 else 3*x-2 if d*x*x+e*x+f<=0 "
            "else -4 if g*x*x+h*x+i>0 else x*x-x-tail for x in range(n))",
            dict(n=12, a=1, b=0, c=-9, d=1, e=-7, f=12, g=-1, h=14, i=-45, tail=3),
            (12, ("if", "<", 1, 0, -9, ("+", ("*", 2, "x"), 1),
                  ("if", "<=", 1, -7, 12, ("-", ("*", 3, "x"), 2),
                   ("if", ">", -1, 14, -45, -4, ("-", ("-", square, "x"), 3))))),
        ),
        (
            "dual-adjustment",
            "sum(fixed if a*x*x + b*x + c == 0 else "
            "(x + fee if d*x*x + e*x + f > 0 else 3) - "
            "(2*x if g*x*x + h*x + i <= 0 else -1) for x in range(n))",
            dict(n=11, fixed=-11, a=1, b=-11, c=24, fee=17, d=0, e=-1, f=6,
                 g=-1, h=10, i=-21),
            (11, ("if", "==", 1, -11, 24, -11,
                  ("-", ("if", ">", 0, -1, 6, ("+", "x", 17), 3),
                   ("if", "<=", -1, 10, -21, ("*", 2, "x"), -1)))),
        ),
        (
            "degree-eight",
            "sum(0 if a*x*x + b*x + c != 0 else "
            "(x*x if d*x*x + e*x + f < 0 else x - 1) * (x*x*x) * (x*x*x) "
            "for x in range(n))",
            dict(n=11, a=1, b=-11, c=18, d=1, e=0, f=-25),
            (11, ("if", "!=", 1, -11, 18, 0,
                  ("*", ("*", ("if", "<", 1, 0, -25, square, ("-", "x", 1)), cube),
                   cube))),
        ),
        (
            "edge-switch",
            "sum(bonus if a*x*x + b*x + c > 0 else "
            "(x - 2 if d*x*x + e*x + f >= 0 else 3*x + 1) + fee for x in range(n))",
            dict(n=end, a=1, b=-(r+s), c=r*s, d=-1, e=2*s, f=-s*s, bonus=1, fee=-4),
            (end, ("if", ">", 1, -(r+s), r*s, 1,
                   ("+", ("if", ">=", -1, 2*s, -s*s, ("-", "x", 2),
                          ("+", ("*", 3, "x"), 1)), -4))),
        ),
        (
            "retained",
            "sum(base2 - x*(x - 1) if a*x*x + b*x + c <= 0 else "
            "0 * (tier_2 if d*x*x + e*x + f == 0 else x + -3) for x in range(n))",
            dict(n=6, base2=12, a=0, b=0, c=0, d=1, e=-4, f=4, tier_2=23),
            (6, ("if", "<=", 0, 0, 0, ("-", 12, ("*", "x", ("-", "x", 1))),
                 ("*", 0, ("if", "==", 1, -4, 4, 23, ("+", "x", -3))))),
        ),
        (
            "nested-width",
            "sum((x + 3) * (fee if a*x*x + b*x + c >= 0 else "
            "x - (risk if d*x*x + e*x + f != 0 else -3)) + -8 for x in range(n))",
            dict(n=13, fee=-8, a=-1, b=2, c=3, risk=1000000, d=0, e=2, f=-14),
            (13, ("+", ("*", ("+", "x", 3),
                       ("if", ">=", -1, 2, 3, -8,
                        ("-", "x", ("if", "!=", 0, 2, -14, 1000000, -3)))), -8)),
        ),
    )
