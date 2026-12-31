"""Hand-derived totals for crossing, nested and almost coincident windows."""


def _window(first, last, yes, no=0):
    return ("if", "<=", 1, -first - last, first * last, yes, no)


def _power(base, degree):
    value = base
    for _ in range(1, degree):
        value = ("*", value, base)
    return value


def _odd_sum(first, last):
    return (last + 1)**2 - first**2


def cases():
    limit = 10**15

    singleton = ("*", ("if", "==", 0, 0, 0, -11, 4), _window(0, 1, 7, -3))
    touching = ("*", _window(2, 7, ("-", "x", 9)), _window(7, 13, ("+", "x", 1)))

    # (2x-5)(2x-19) and -(2x-13)(2x-25) select 3..9 and 7..12.
    halves = ("*", ("if", "<", 4, -48, 95, "x", 0),
              ("if", ">", -4, 76, -325, ("-", "x", 10), 0))

    # The open interval (m - 1/limit, m + 1/limit) contains only m.
    m = limit - 11
    thin = ("*", ("if", ">", 0, limit, 1 - limit*m, ("+", "x", 1), 0),
            ("if", "<", 0, limit, -1 - limit*m, -11, 0))

    # Of two adjacent roots, only the larger falls in the second window.
    root = limit - 4
    spikes = ("if", "==", 1, 1 - 2*root, (root - 1)*root, ("*", "x", "x"), -2)
    twins = ("*", spikes, _window(root, root + 1, -3))

    # Inside (a,c), only b..c-1 can receive x. The other branch sees
    # exactly one of its two exceptions, at c.
    a, b, c, d = limit // 6, limit // 3, 2 * limit // 3, limit - 5
    inset = ("if", "<", 1, -a-c, a*c, _window(b, d, "x", -5),
             ("if", "!=", 1, -b-c, b*c, -5, 17))
    inset_sum = -5 * (limit - 3) + (c-b) * (b+c-1) // 2 + 5 * (c-b) + 22

    # The product of rates is (-2 + 7I)(4 - 7J) for closed windows I,J.
    a, b, c, d = limit // 9, limit // 3, 4 * limit // 5, limit - 15
    weights = ("*", _window(a, c, 5, -2), ("if", ">=", -1, b+d, -b*d, -3, 4))
    crossed = ("*", weights, ("+", ("*", 2, "x"), 1))
    crossed_sum = (-8 * (limit - 7)**2 + 28 * _odd_sum(a, c)
                   + 14 * _odd_sum(b, d) - 49 * _odd_sum(b, c))

    # Two degree-eight charges cancel except at one endpoint.
    start, end = limit // 4 + 1, limit - 2
    charge = ("*", _power(("-", "x", 999983), 8), _power(1000000, 7))
    residual = ("-", _window(start + 1, end, charge), _window(start, end, charge))
    residual_sum = -(start - 999983)**8 * 1000000**7

    return (
        ("singleton", 1, singleton, -77),
        ("touching", 16, touching, -16),
        ("halves", 18, halves, -46),
        ("thin", limit, thin, -11 * (m + 1)),
        ("twins", limit - 1, twins, 6 - 3 * root**2),
        ("inset", limit - 3, inset, inset_sum),
        ("crossed", limit - 7, crossed, crossed_sum),
        ("residual", limit, residual, residual_sum),
    )
