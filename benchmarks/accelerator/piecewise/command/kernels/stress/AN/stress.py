"""Pairs of isolated adjustments at different levels of a calculation."""


def cases():
    # The first day gets a credit. Closing day adds a fee to the daily rate.
    rate = ("+", 27, ("*", 2, "x"))
    special = ("if", "==", 0, 1, 0, -12, ("+", rate, 7))
    monthly = ("if", "==", 1, -30, 0, special, rate)

    # Two batches depart from unit pricing. The first pays a flat fee,
    # the second a reduced rate on every piece. The quadratic opens down.
    a, b = 5101, 185013
    pieces = ("+", "x", 1)
    invoice = ("if", "!=", -1, a+b, -a*b, ("*", 5, pieces),
               ("if", "<", 0, 1, -b, 35, ("*", 2, pieces)))

    # Drop one invalid measurement outside the square. Only the other
    # flagged reading gets the replacement timing residual of -21 ticks.
    n = 10**15
    r, s = n-2003, n-5
    origin = ("*", 1000000, ("*", 1000000, 1000))
    residual = ("if", "==", 1, -r-s, r*s, -21, ("-", "x", origin))
    timing = ("if", "==", 1, -2*r, r*r, 0, ("*", residual, residual))

    # Change in the eighth raw moment of a latency sweep. Reset one bad
    # sample and add one tick to another, leaving the sample between intact.
    m = 10**12 + 1
    u, v = m//2 - 1, m//2 + 1
    repair = ("if", "==", 0, 1, -u, 0, ("+", "x", 1))
    fixed = ("if", "==", 1, -u-v, u*v, repair, "x")
    original = "x"
    for _ in range(3):
        fixed = ("*", fixed, fixed)
        original = ("*", original, original)
    change = ("-", fixed, original)

    return (("monthly", 31, monthly), ("batches", 193000, invoice),
            ("timing", n, timing), ("latency", m, change))
