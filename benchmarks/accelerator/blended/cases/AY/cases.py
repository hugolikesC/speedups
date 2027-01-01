"""Six exact charge totals with sign changes one position apart."""


def cases():
    """Use endpoint differences, paired sums and a short hand tally."""
    cap = 10**15

    # y = -x + floor((x-k)/cap). The final two positions k-1, k
    # both reach -k and no earlier position does. Subtract their bills.
    k = cap - 1
    bill = ("*", "x", ("*", "y", "y"))
    last = ("if", "x", "<", 0, 1, -k, bill, ("-", 0, bill))
    gate = ("if", "y", "<=", 1, 2*k, k*k, last, 0)
    plateau = ("Final tied charges", cap, -k, -k, cap, gate, -k*k)

    # The two adjacent roots p, p+1 replace two unit charges. Their
    # rounded levels are 2t-1 and 2t, so the net is (p+1)^3 - p^3.
    n = cap - 13
    t = cap // 7
    p = 3*t
    cube = ("*", "x", ("*", "x", "x"))
    special = ("if", "y", ">=", 0, 1, -2*t, cube, ("-", 0, cube))
    gate = ("if", "x", "!=", 1, -2*p-1, p*(p+1), 1, special)
    roots = ("Adjacent cubic adjustments", n, 2, -1, 3, gate,
             n - 1 + 3*p*(p+1))

    # At p-1, p, p+1, p+2 the declining levels are 2, 1, -1, -2.
    # The line skips level zero, where a separate fee would apply.
    p = cap // 4
    bill = ("*", "y", ("*", "x", "x"))
    zero_fee = ("if", "y", "==", 0, 1, 0, 9999, 0)
    gate = ("if", "y", "==", 1, 0, -1, bill, zero_fee)
    jump = ("Jump across the zero fee", 2*p+2, -3, 3*p+2, 2, gate,
            -2*p - 1)

    # x+2y is 0 on even positions and -1 on odd ones. Pair the squares
    # as (2j)^2 - (2j+1)^2 = -4j-1 and include the final (2k)^2.
    # This gives k*(2k+1). Reversing just the odd p adds 2*p^2.
    k = 10**13 + 137
    p = 2*(k // 2) + 1
    sign = ("+", 1, ("*", 2, ("+", "x", ("*", 2, "y"))))
    flip = ("if", "x", ">", -1, 2*p, 1-p*p, ("-", 0, sign), sign)
    bill = ("*", ("*", "x", "x"), flip)
    alternating = ("One reversed debit", 2*k+1, -1, 0, 2, bill,
                   k*(2*k+1) + 2*p*p)

    # Each level from -h through h-1 occupies four positions. With
    # negative levels credited, the paired magnitudes cancel except
    # for levels -h and 0, leaving 4*h^2. The last two steps differ
    # only at s+1, where they change a unit debit into a unit credit.
    h = 10**14 - 1
    s = 4*h
    base = ("if", "y", "<", 0, 10**30, 0, 1, -1)
    early = ("if", "x", "<=", 0, 1, -s, 1, -1)
    late = ("if", "x", "<", 0, 1, -s-2, 1, -1)
    sign = ("+", base, ("-", late, early))
    bill = ("*", ("+", 1, ("*", "y", "y")), sign)
    steps = ("Single credit inside a debit block", 8*h, 1, -s, 4,
             bill, 4*h*h + 2)

    # Only x = 2..6 has -2 <= y <= 3, with levels -2, -1, 1, 2, 3.
    # The debit roots 3 and 5 give the signed tally 9 - 4 + 5 - 21 + 55.
    bill = ("+", 1, ("*", "x", ("*", "y", "y")))
    sign = ("if", "x", "==", 1, -8, 15, -1, 1)
    gate = ("if", "y", ">=", -1, 1, 6, ("*", sign, bill), 0)
    short = ("Five alternating charges", 13, 7, -23, 5, gate, 44)

    return plateau, roots, jump, alternating, steps, short
