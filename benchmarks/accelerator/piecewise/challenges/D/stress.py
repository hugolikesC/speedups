"""Exact totals at and between repeated roots."""


def _eighth(value):
    square = ("*", value, value)
    fourth = ("*", square, square)
    return ("*", fourth, fourth)


def cases():
    limit = 10**15
    last = limit - 1
    middle = (limit - 4) // 2
    r = limit - 5

    # Only the last three positions contribute. Their costs before the outer
    # multiplication are -r, r + 6 and -11 respectively.
    third = ("if", "==", 1, -2 * (r + 2), (r + 2)**2, -11, 0)
    second = ("if", ">=", -1, 2 * (r + 1), -(r + 1)**2, ("+", "x", 5), third)
    adjacent = ("if", "!=", 1, -2 * r, r * r, second, ("-", 0, "x"))

    increment = ("-", _eighth(("+", "x", 1)), _eighth("x"))
    flat = ("if", ">", 0, 0, 0, -99, ("if", "==", 0, 0, 0, increment, 7))

    return (
        (
            "empty", 0,
            ("if", "==", 1, 0, 0, 17, -1),
            0,
        ),
        (
            "origin", 1,
            ("if", ">=", -(10**30), 0, 0, ("*", -1000000, ("-", "x", 1)), -8),
            1000000,
        ),
        (
            "last", limit,
            ("if", "<=", 1, -2 * last, last * last, _eighth("x"), -1),
            last**8 - last,
        ),
        (
            "outside", limit,
            ("if", "<", -1, 2 * limit, -limit * limit, ("-", 25, ("*", 2, "x")), 1000000),
            limit * (26 - limit),
        ),
        (
            "fraction", limit - 1,
            ("if", "==", 4, -4 * last, last * last, ("*", "x", "x"), -3),
            -3 * (limit - 1),
        ),
        (
            "neighbors", limit - 2,
            ("*", adjacent, ("+", "x", 1)),
            -4 * r - 21,
        ),
        (
            "flat", limit - 7,
            flat,
            (limit - 7)**8,
        ),
        (
            "hole", limit - 3,
            ("if", ">", 4, -8 * middle, 4 * middle * middle,
             ("+", ("*", 2, "x"), 1), -13),
            (limit - 3) * (limit - 4) - 13,
        ),
    )
