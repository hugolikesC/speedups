"""Products of two tariffs with closely spaced nonintegral crossings."""


def cases():
    # Moving the even score 2(x-L)(x-R) by one either way moves both
    # roots across integer slots. Only the outer tariff applies at L and R.
    n = 10**15
    left, right = n // 5, 4 * n // 5
    b, c = -2 * (left + right), 2 * left * right
    outer = ("if", "<", 2, b, c - 1, -5, 2)
    inner = ("if", "<=", 2, b, c + 1, 7, 3)
    width = right - left + 1
    nested = -35 * (width - 2) - 15 * 2 + 6 * (n - width)

    # The unit shifts include both ends of [0,m] and [m,2m].
    # The roots on either side of m enclose just one shared slot.
    m, scale = 5 * 10**11, 10**6
    early = ("if", "<=", scale, -scale * m, -1, 4, -2)
    late = ("if", ">", -scale, 3 * scale * m, 1 - 2 * scale * m * m, 6, 5)
    shared = 20 * m + 24 - 12 * m

    # With y = D(x-h), y²-1 is negative only at h. The interval
    # between the roots of (y-2)(y-3) contains no multiple of D.
    size, d = 10**9, 10**6
    h = size // 2
    a, t = d * d, d * h
    narrow = ("if", "<", a, -2 * d * t, t * t - 1, -8, 3)
    missed = ("if", "<", a, -d * (2 * t + 5), (t + 2) * (t + 3), 99, 7)
    isolated = -56 + 21 * (size - 1)

    return (
        ("nested", n, ("*", outer, inner), nested),
        ("handover", 2 * m + 1, ("*", early, late), shared),
        ("sliver", size, ("*", narrow, missed), isolated),
    )
