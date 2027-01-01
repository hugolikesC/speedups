"""One-time charges on either side of a change in the rounded level."""


def _cube(term):
    return ("*", term, ("*", term, term))


def cases():
    limit = 10**15
    scale = ("*", 10000, ("*", 10000, 10000))
    unit = 10**12

    # Two plateaus of equal length. At x=k-1 and k the two cubic charges
    # use the same base k, leaving just the extra unit on the earlier bill.
    k = limit // 2
    debit = ("+", 1, ("*", scale, _cube(("+", "x", 1))))
    credit = ("-", 0, ("*", scale, _cube("x")))
    kind = ("if", "y", "==", 0, 1, 0, debit, credit)
    balance = ("Cubic charges cancel across the midpoint", limit, 1, 0, k,
               ("if", "x", "==", 1, 1-2*k, k*(k-1), kind, 0), 1)

    # For x through k-1 the numerator is nonnegative. At k it becomes
    # -1. Intersecting the two date windows with the two levels leaves
    # one date each. The difference of their squares is 1-2*k.
    k = limit-23
    old = ("if", "x", ">=", 0, 1, 1-k, ("*", "x", "x"), 0)
    new = ("if", "x", "<=", 0, 1, -k, ("*", "x", "x"), 0)
    net = ("if", "y", ">=", 0, 1, 0, old, ("-", 0, new))
    falling = ("A debit and a refund at the first negative level",
               limit, -1, k-1, limit-15, ("*", scale, net), unit*(1-2*k))

    # At x=k the numerator reaches 13*q+3. The previous value is 13*q-2
    # and the next two are 13*q+8 and 13*q+13. Only k and k+1 have y=q.
    h = 10**13 + 17
    k, q = 13*h+2, 5*h
    charge = ("*", scale, ("*", "x", ("*", "y", "y")))
    bill = ("if", "x", "!=", 1, -2*k, k*k, 7, charge)
    overshoot = ("First date after a threshold overshoot", 2*k, 5, -7, 13,
                 ("if", "y", ">=", -1, 2*q, -q*q, bill, 0), unit*k*q*q+7)

    # y=x through j, then y=x-1. The two roots j and j+1 in y include
    # three dates. Dropping x=j leaves the last j and the first j+1.
    j = limit-4
    gate = ("if", "x", ">", 0, 1, -j, ("*", scale, _cube("y")), 0)
    pair = ("Adjacent roots across a two-date plateau", limit, limit-1, j, limit,
            ("if", "y", "<=", 1, -2*j-1, j*(j+1), gate, 0),
            unit*(j**3+(j+1)**3))

    # At x=9*h-1 the level is -4*h. It drops by one at x=9*h.
    # Only the latter pays a supplement to the ordinary linear tariff.
    h = 10**14 - 1
    k, n = 9*h, limit-1
    fee = ("if", "y", "<", 0, 1, 4*h, ("*", scale, ("*", "y", ("*", "x", "x"))), 0)
    dates = ("if", "x", ">=", -1, 2*k-1, -k*(k-1), fee, 0)
    supplement = ("One adjustment within a long descending schedule", n, -4, -1, 9,
                  ("+", ("*", 5, "x"), dates), 5*n*(n-1)//2 - unit*(4*h+1)*k*k)

    # Only dates 19 and 20 qualify. Their rounded levels are -1 and 0.
    price = ("if", "y", "<", 0, 1, 0, -9781, 9997)
    short = ("Two fixed payments at an exact zero crossing", 101, 3, -60, 7,
             ("if", "x", "<=", 1, -39, 380, ("*", scale, price), 0), 216*unit)
    return balance, falling, overshoot, pair, supplement, short
