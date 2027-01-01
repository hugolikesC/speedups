"""Eight exact input and output pairs for a restricted range-sum reader."""


def _wrap(text, count):
    return "(" * count + text + ")" * count


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))

    # Twenty-three operators above the final leaf.
    chain = "".join(f"{k}-(" for k in range(1, 24)) + "endtime" + ")" * 23
    branch = c
    for k in range(23, 0, -1):
        branch = ("-", k, branch)

    # Sixteen copies of a two-leaf difference, with every node retained.
    group = "(d-0)"
    for operator in "+-+-":
        group = "(" + group + operator + group + ")"
    pair = ("+", ("-", d, 0), ("-", d, 0))
    four = ("-", pair, pair)
    eight = ("+", four, four)
    wide = ("-", eight, eight)

    return (
        (
            "wrappedindex",
            "sum ( " + _wrap("insum_for", 22)
            + "  for   insum_for    in   range ( 1000000000000000 ) )",
            {},
            (((10**15,),), a),
        ),
        (
            "signedleaf",
            "sum(-1-" + _wrap("-1000000", 20)
            + "*(inner--7) for i in range(n) for inner in range(3*i+1))",
            {"n": 0},
            (((0,), (1, 3)), ("-", -1, ("*", -1000000, ("-", b, -7)))),
        ),
        (
            "wrappedzero",
            "sum(bias+A*" + _wrap(" scale ", 18)
            + "*(B--2) for A in range(m) for B in range(pad+2*A+A))",
            {"bias": -5, "scale": 0, "m": 8, "pad": 4},
            (((8,), (4, 3)), ("+", -5, ("*", ("*", a, 0), ("-", b, -2)))),
        ),
        (
            "rightchain",
            "sum(" + chain + " for s in range(3) for t in range(s) "
            "for endtime in range(1 + 2*s + t + s))",
            {},
            (((3,), (0, 1), (1, 3, 1)), branch),
        ),
        (
            "fullcolumns",
            "sum(u*v*(w*x)*y for u in range(5) for v in range(2*u+q) "
            "for w in range(v+u+3) for x in range(2*w+v+7*u+u) "
            "for y in range(3*v+2*x+5*w+q+7*u+5*v+3*w+6*x+u+1))",
            {"q": 10**15 - 1},
            (
                ((5,), (10**15 - 1, 2), (3, 1, 1), (0, 8, 1, 2),
                 (10**15, 8, 8, 8, 8)),
                ("*", ("*", ("*", a, b), ("*", c, d)), e),
            ),
        ),
        (
            "minusrun",
            "sum(k--8-p*-3+0-k*(2-k) for k in range(11))",
            {"p": -1000000},
            (
                ((11,),),
                ("-", ("+", ("-", ("-", a, -8), ("*", -1000000, -3)), 0),
                 ("*", a, ("-", 2, a))),
            ),
        ),
        (
            "prefixes",
            "  sum    ( (before - before1) * rate + range_for  "
            "for  before  in   range    (  m  )   for    before1    in range( before )  "
            "for   range_for in range ( 2 * before1 + before + m )  )  ",
            {"rate": -9, "m": 7},
            (((7,), (0, 1), (7, 1, 2)), ("+", ("*", ("-", a, b), -9), c)),
        ),
        (
            "balanced",
            "sum(" + group + " for a in range(3) for b in range(a+1) "
            "for c in range(2*b+1) for d in range(a+c))",
            {},
            (((3,), (1, 1), (1, 0, 2), (0, 1, 0, 1)), wide),
        ),
    )
