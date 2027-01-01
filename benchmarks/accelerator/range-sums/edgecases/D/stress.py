"""Eight valid range totals with exact, unsimplified reader outputs."""


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))

    # Sixteen two-leaf blocks and fifteen joins make 63 expression nodes.
    block = "(((component_count)) - ((unit_credit_due)))"
    tree = ("-", a, 5)
    for op in ("+", "-", "+", "+"):
        block = "(" + block + " " + op + " " + block + ")"
        tree = (op, tree, tree)

    return (
        (
            "leaf",
            "  sum ( " + "(" * 20 + "info" + ")" * 20
            + "  for  info  in  range ( 0 ) )  ",
            {},
            (((0,),), a),
        ),
        (
            "signed",
            "sum( (( ( (-1000000) ) * ((price)) )) for lot in range(limit) )",
            {"price": -999999, "limit": 10**15},
            (((10**15,),), ("*", -1000000, -999999)),
        ),
        (
            "right",
            "sum( (( ((i)) - (( (j) - ((i-1)) )) )) "
            "for i in range(n) for j in range(i+1))",
            {"n": 11},
            (((11,), (1, 1)), ("-", a, ("-", b, ("-", a, 1)))),
        ),
        (
            "neighbors",
            "sum( (((i+2))) * (((j-3))) - (((k))) "
            "for i in range(8) for j in range(i) for k in range(2*j+3*i+4))",
            {},
            (((8,), (0, 1), (4, 3, 2)), ("-", ("*", ("+", a, 2), ("-", b, 3)), c)),
        ),
        (
            "chains",
            "sum(i*-7*j--3-k+0 for i in range(2) for j in range(17) for k in range(0))",
            {},
            (((2,), (17, 0), (0, 0, 0)), ("+", ("-", ("-", ("*", ("*", a, -7), b), -3), c), 0)),
        ),
        (
            "names",
            "sum( for1 + beforein * range_0 - sum2 * Sum2 + sum_min "
            "for for1 in range(rangeN) for beforein in range(for1) "
            "for range_0 in range(beforein+for1) "
            "for sum2 in range(range_0) for Sum2 in range(sum2 + rangeN))",
            {"rangeN": 17, "sum_min": -9},
            (
                ((17,), (0, 1), (0, 1, 1), (0, 0, 0, 1), (17, 0, 0, 0, 1)),
                ("+", ("-", ("+", a, ("*", b, c)), ("*", d, e)), -9),
            ),
        ),
        (
            "bounds",
            "sum(t + q*r*s for q in range(4) for r in range(q+q+6*q+u) "
            "for s in range(1*r + 8*q + u + 2 + u + 2*r) "
            "for t in range(3*s+q+1+4*s+7*q+s+cap))",
            {"u": 5, "cap": 10**15 - 1},
            (
                ((4,), (5, 8), (12, 8, 3), (10**15, 8, 0, 8)),
                ("+", d, ("*", ("*", a, b), c)),
            ),
        ),
        (
            "maximum",
            "sum(" + block + " for component_count in range(8))",
            {"unit_credit_due": 5},
            (((8,),), tree),
        ),
    )
