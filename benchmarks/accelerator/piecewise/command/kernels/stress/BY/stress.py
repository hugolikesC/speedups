"""Flat rates overriding distance-based tariffs with many hidden boundaries."""


def _zones(center, unit, count, outside):
    # Binary search concentric zones. Each radius has two integer roots.
    def split(lo, hi):
        if lo == hi:
            return outside if lo == count else 2 * lo - 45
        mid = (lo + hi) // 2
        radius = (2 * mid + 1) * unit
        return ("if", "<=", 1, -2 * center, center * center - radius * radius,
                split(lo, mid), split(mid + 1, hi))

    return split(0, count)


def cases():
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)

    # (2*x - 63)^2 cannot vanish at an integer. Hidden sign changes
    # collectively cover every interior boundary from 1 through 63.
    odd = ("if", ">", 4, -252, 3969, -17, _zones(32, 1, 16, eighth))

    # The override expires for just the last position, which needs x^8.
    expiry = ("if", "<", 0, 1, -199999, 29,
              _zones(100000, 1000, 39, eighth))

    # Even at the peak the test polynomial misses zero by one.
    # The dormant schedule contains 46 thresholds with 92 distinct roots.
    n = 10**15
    peak = n - 2
    hidden = ("if", ">=", -1, 2 * peak, -peak * peak - 1,
              _zones(n // 2, 5 * 10**12, 46, 500000), 1000000)

    # Each factor has two exceptions. Only the shared one needs x^8.
    m = 10**12 + 39
    h = m - 2
    left = ("if", "!=", 1, -h - 1, h, -5,
            _zones(m // 2, 10**10, 19, fourth))
    right = ("if", "==", 1, -2 * h - 1, h * (h + 1),
             _zones(m // 2 + 10**9, 10**10, 19, fourth), 7)
    return (("odd", 64, odd), ("expiry", 200000, expiry),
            ("hidden", n, hidden), ("shared", m, ("*", left, right)))
