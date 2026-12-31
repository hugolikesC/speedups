"""Exact signed charges with zero on either side of a conditional."""


def _eighth(term):
    square = ("*", term, term)
    fourth = ("*", square, square)
    return ("*", fourth, fourth)


def cases():
    x = "x"
    n = 10**15
    last = n - 1
    start = n - 2
    root = n - 4
    centre = 10**12 - 1
    scale = 10**6
    rate = ("-", 3, ("*", 2, x))
    full = n * (4 - n)
    outside = ("if", "<=", 1, -16, 55, 0, ("-", x, 20))
    inside = ("if", ">", -1, 16, -55, ("-", 10, x), 0)
    multiplier = ("if", "==", 0, 1, -7, 0, ("+", x, 1))
    half = n // 2
    size = ("*", 1000000, ("*", 1000000, 1000))
    centred = ("-", ("+", ("*", 2, x), 1), size)
    left = ("if", "<", 0, n, 1 - n*half, centred, 0)
    right = ("if", "<=", 0, n, -1 - n*half, 0, centred)
    return (
        (
            "origin",
            1,
            ("if", "!=", 0, 0, 0, 0, ("-", ("*", 2, x), 11)),
            -11,
        ),
        (
            "tail",
            n,
            ("if", ">", 0, -n, n*start - 1, 0, ("-", ("*", 4, x), ("*", x, x))),
            start * (4 - start) + last * (4 - last),
        ),
        (
            "adjacent",
            n - 1,
            ("if", ">=", -1, 2*root + 1, -root*(root + 1),
             ("+", ("*", x, x), ("-", x, 5)), 0),
            2 * (root + 1)**2 - 10,
        ),
        (
            "pinhole",
            n,
            ("if", "<", scale, -2*scale*centre, scale*centre**2 - 1, 0, rate),
            full - (3 - 2*centre),
        ),
        (
            "nozero",
            n,
            ("if", "<=", -scale, 2*scale*centre, -scale*centre**2 - 1, rate, 0),
            full,
        ),
        (
            "double",
            n,
            ("if", "!=", 1, -2*last, last**2,
             ("-", _eighth(x), _eighth(("+", x, 1))), 0),
            -(last**8),
        ),
        (
            "overlay",
            18,
            ("*", ("+", outside, inside), multiplier),
            -260 - 494 + 56,
        ),
        (
            "balance",
            n,
            ("+", left, right),
            -1,
        ),
    )
