"""Exact charges at the edges of squared-distance bands."""


def cases():
    # Compare (k + x - 15)^2 with k^2 plus and minus one. Only index
    # 15 lies between the thresholds. Cancel the common k^2 first.
    k = 10**28
    b, c = 2 * (k - 15), 225 - 30 * k
    inner = ("if", "<=", 1, b, c + 1, -7, ("*", "x", "x"))
    band = ("if", "<=", 1, b, c - 1, inner, 11)

    # A descending balance r(r+1) - (r + x - j)^2 changes sign
    # between j and j+1. Its discriminant is (2r+1)^2 minus one.
    r, j = 10**24, 83_173
    b, c = -2 * (r - j), r + j * (2 * r - j)
    balance = ("if", ">", -1, b, c, ("+", 17, "x"), -31)
    nohit = ("if", "==", -1, b, c, 999_999, 0)
    ledger = ("+", balance, nohit)

    # The discriminant of x(x+1) - t^2 is (2t)^2 plus one.
    # There is no exact tie. The final three indices pay the higher rate.
    n = 10**15
    t = n - 3
    rate = ("if", "<", 1, 1, -t*t, 5, 19)
    weight = ("if", "!=", 1, 1, -t*t, ("+", "x", 1), -1)
    tariff = ("*", rate, weight)

    # Two strict tests isolate the radius itself at indices 1 and n-1.
    # The eighth power makes losing the last point especially costly.
    h = n // 2
    offset = h*h - (h-1)**2
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    rim = ("if", ">", 1, -2*h, offset + 1, ("*", fourth, fourth), 0)
    penalty = ("if", "<", 1, -2*h, offset - 1, rim, 0)

    return (("band", 33, band), ("ledger", 199_999, ledger),
            ("tariff", n, tariff), ("rim", n, penalty))
