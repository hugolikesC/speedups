"""Strict quadratic rate rules with two distinct integer roots apiece."""


def _rule(op, scale, left, right, yes, no):
    return ("if", op, scale, -scale * (left + right), scale * left * right, yes, no)


def cases():
    size = 10**15
    middle = size // 2
    near_end = size - 3
    short_end = size - 11
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    charge = ("+", ("*", square, "x"), 7)
    inner = _rule("<", 4, middle - 2, middle + 2, charge, 0)
    outer = _rule(">", 4, middle - 2, middle + 2, charge, 0)

    return (
        (
            "single", 1,
            _rule("<", -(10**30), 0, 1, 91, -7),
            -7,
        ),
        (
            "lefttrim", 9,
            _rule(">", -3, -3, 4, ("+", ("*", 2, "x"), 7), ("-", 3, "x")),
            40 - 15,
        ),
        (
            "neighbors", size,
            _rule("<", 1, near_end, near_end + 1, eighth, ("-", 5, "x")),
            5 * size - size * (size - 1) // 2,
        ),
        (
            "needle", size - 1,
            _rule(">", -1, near_end - 1, near_end + 1, eighth, 0),
            near_end**8,
        ),
        (
            "outside", size,
            _rule("<", -1, 1, size - 2, ("+", square, 3), -2),
            (size - 1)**2 + 6 - 2 * (size - 2),
        ),
        (
            "rootcharges", size,
            ("-", charge, ("+", inner, outer)),
            (middle - 2)**3 + (middle + 2)**3 + 14,
        ),
        (
            "overlap", size - 7,
            ("*",
             _rule(">", -(10**29), 1, 5, ("+", 2, "x"), 0),
             _rule("<", 4 * 10**28, 3, 7, ("-", 10, "x"), 0)),
            36,
        ),
        (
            "endpoints", short_end,
            _rule("<", 1, 0, short_end, ("*", "x", ("-", "x", 1)), -113),
            short_end * (short_end - 1) * (short_end - 2) // 3 - 113,
        ),
    )
