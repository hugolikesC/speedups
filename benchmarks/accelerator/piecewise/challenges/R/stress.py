"""Eight exact signed cost totals, including all six comparison operators."""


def _signature(a, b, c):
    # The six weights give different charges on negative, zero and positive inputs.
    tests = (("<", 1), ("<=", 2), ("==", 4), ("!=", 8), (">=", 16), (">", 32))
    parts = tuple(("if", op, a, b, c, charge, 0) for op, charge in tests)
    return ("+", ("+", parts[0], parts[1]),
            ("+", ("+", parts[2], parts[3]), ("+", parts[4], parts[5])))


def cases():
    n = 10**15
    mid = n - 3
    signed = _signature(1, -2 * mid, mid * mid - 1)

    last = n - 1
    step = n + 1
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    # The exact roots lie just below and just above the final index.
    above = ("if", ">", 0, step, 1 - step * last, eighth, 0)
    below = ("if", "<", 0, step, -1 - step * last, 1, 0)

    r = n // 2 - 1
    half = ("if", "==", 2, -4 * r - 1, r * (2 * r + 1), ("-", 0, "x"), 3)
    edge = ("if", "!=", -1, last + n, -last * n, "x", -11)
    touch = ("if", ">=", -1, 2 * mid, -mid * mid, -7, 1)

    s = 10**12 - 1
    scale = 10**6
    b = -2 * s * scale
    c = scale * s * s
    narrow = ("if", "<=", scale, b, c - 1, square, 0)
    empty = ("if", "<=", scale, b, c + 1, square, 0)

    lo = (n - 5) // 4
    split, hi = 2 * lo, 3 * lo
    active = ("if", "<", 1, -lo - hi, lo * hi, ("-", "x", 3), 0)
    rate = ("if", ">=", 0, -1, split, 2, -1)
    early = (split - lo) * (lo + split - 5) // 2
    late = (hi - split - 1) * (split + hi - 6) // 2

    return (
        ("signature", n, signed, 11 + 2 * 22 + (n - 3) * 56),
        ("flat", 1, _signature(0, 0, 0), 22),
        ("bracket", n, ("*", above, below), last**8),
        ("half", n - 1, half, 3 * (n - 2) - r),
        ("edge", n, edge, (last - 1) * last // 2 - 11),
        ("touch", n - 2, touch, n - 2 - 8),
        ("sliver", n - 4, ("-", narrow, empty), s * s),
        ("bands", n - 5, ("*", active, rate), 2 * early - late),
    )
