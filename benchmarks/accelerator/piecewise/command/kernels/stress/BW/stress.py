"""Exact costs when equivalent formulas visit their operands in different orders."""


def cases():
    # The quote changes format at slot 7. Special orders fall exactly
    # on the first discounted slot and the first slot after it.
    rate = ("if", "<=", 1, -14, 40, ("-", "x", 3), 2)
    units = ("if", "==", 1, -15, 44, 7, ("+", "x", 1))
    quote = ("if", "<", 0, 1, -7, ("*", units, rate), ("*", rate, units))

    # Two production lines exchange load. The incoming line starts at zero
    # but has a nonzero slope. The combined load is flat only in the overlap.
    incoming = ("if", ">=", 0, 1, -60000, ("-", "x", 60000), 0)
    outgoing = ("if", "<", 0, 1, -140000, ("-", 140000, "x"), 0)
    load = ("if", "<=", 1, -200000, 60000 * 140000,
            ("+", incoming, outgoing), ("+", outgoing, incoming))
    production = ("*", load, ("+", 2, "x"))

    # Invoice and payment cancel except for a one-cent credit per unit
    # at two consecutive roots. The first root also changes both factors.
    n = 10**15
    k = n - 4
    price = ("if", "==", 1, -2*k, k*k, -11, 17)
    volume = ("if", "<", 0, 1, -k, ("*", "x", "x"), ("+", "x", 1))
    paid = ("if", "!=", 1, -2*k - 1, k*(k + 1),
            ("*", price, volume), ("*", ("-", price, 1), volume))
    credit = ("-", ("*", volume, price), paid)

    # Two fourth-power penalties overlap. The active degree runs through
    # 0, 4, 8, 4 and 0 while the factor order flips at the last shared slot.
    h = 10**12
    a = ("if", "<=", 1, -4*h, 3*h*h, "x", 4)
    b = ("if", ">", -1, 6*h, -8*h*h, ("-", "x", 1), -2)
    left = ("*", ("*", a, a), ("*", a, a))
    right = ("*", ("*", b, b), ("*", b, b))
    penalty = ("if", ">=", 0, 1, -3*h, ("*", right, left), ("*", left, right))

    return (("quote", 19, quote), ("production", 200000, production),
            ("credit", n, credit), ("penalty", 5*h + 1, penalty))
