"""Exact range-reader controls with closely related index names."""


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))

    stem = "ledger_" + "s" * 112
    x, y, rate = stem + "x", stem + "y", stem + "X"
    long_source = (
        f"sum(({y}-{rate})*({x}+1) for {x} in range(4) for {y} in range(2*{x}+1))"
    )

    # Nine leaves grouped to the left, then 23 grouped to the right.
    left = right = a
    for _ in range(8):
        left = ("+", left, a)
    for _ in range(22):
        right = ("-", a, right)
    full = "x+" * 8 + "x-(" + "x-(" * 22 + "x" + ")" * 23

    return (
        (
            "suffixes",
            "sum(a1 - a10 * (a - a_1) + A1 * A_1 for a1 in range(a01) "
            "for a in range(a1+1) for a10 in range(a+2*a1+a11) "
            "for a_1 in range(a10+3*a+1) for A1 in range(2*a_1+a1+a10+4*a+2))",
            {"a01": 6, "a11": 8, "A_1": -7},
            (
                ((6,), (1, 1), (8, 2, 1), (1, 0, 3, 1), (2, 1, 4, 1, 2)),
                ("+", ("-", a, ("*", c, ("-", b, d))), ("*", e, -7)),
            ),
        ),
        (
            "embedded",
            "  sum  ( (sumrangeinfor - sumrangein) * (sumrangeinfor1 + sumrangeinfor_1)"
            "   for   sumrangeinfor1  in  range (sumrangein1) "
            "for sumrangein in range ( sumrangeinfor1 + 2 ) "
            "for sumrangeinfor in range(2*sumrangein + sumrangeinfor1 + 3) )  ",
            {"sumrangein1": 51, "sumrangeinfor_1": -8},
            (((51,), (2, 1), (3, 1, 2)), ("*", ("-", c, b), ("+", a, -8))),
        ),
        (
            "longprefix",
            long_source.rjust(800),
            {rate: 17},
            (((4,), (1, 2)), ("*", ("-", b, 17), ("+", a, 1))),
        ),
        (
            "lookalikes",
            "sum(I--2*i - (l - I)*-3 for l in range(L) for I in range(l+1) "
            "for i in range(I+l+1))",
            {"L": 4},
            (
                ((4,), (1, 1), (1, 1, 1)),
                ("-", ("-", b, ("*", -2, c)), ("*", ("-", a, b), -3)),
            ),
        ),
        (
            "coefficients",
            "sum((day-shift)*unit + elapsed*0 for day in range(n) "
            "for shift in range(3*day+cap+day+6+4*day+cap) for elapsed in range(shift))",
            {"unit": -1_000_000, "n": 10**15, "cap": 499_999_999_999_997},
            (
                ((10**15,), (10**15, 8), (0, 0, 1)),
                ("+", ("*", ("-", a, b), -1_000_000), ("*", c, 0)),
            ),
        ),
        (
            "nosimplify",
            "sum((0*cell+(cell-cell)*-1000000--0) for cell in range(0))",
            {},
            (((0,),), ("-", ("+", ("*", 0, a), ("*", ("-", a, a), -1_000_000)), 0)),
        ),
        (
            "associativity",
            "sum(i*j*k*(m*p)-i-j-(k-m) for i in range(2) for j in range(3) "
            "for k in range(4) for m in range(5) for p in range(6))",
            {},
            (
                ((2,), (3, 0), (4, 0, 0), (5, 0, 0, 0), (6, 0, 0, 0, 0)),
                ("-", ("-", ("-", ("*", ("*", ("*", a, b), c), ("*", d, e)), a), b), ("-", c, d)),
            ),
        ),
        (
            "limits",
            "sum(" + full + " for x in range(12))",
            {},
            (((12,),), ("-", left, right)),
        ),
    )
