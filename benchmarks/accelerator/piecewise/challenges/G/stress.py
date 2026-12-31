"""Quadratic cost thresholds with nearly square discriminants."""


def cases():
    n = 10**15
    m = n - 2
    left, right = 10**14 + 7, n - 4
    center = n // 2
    k = center - 9
    scale = 10**10
    r = scale - 1
    last = n - 1
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    return (
        (
            "inward",
            n,
            ("if", "<", 1, -m, 1, ("+", "x", 5), -2),
            (m - 1) * (m + 10) // 2 - 6,
        ),
        (
            "outward",
            n,
            ("if", "<=", -1, m, 1, eighth, -3),
            (m + 1)**8 - 3 * (m + 1),
        ),
        (
            "sandwich",
            n - 1,
            (
                "*",
                ("if", "<", 1, -(left + right), left * right - 1, ("+", "x", 7), 0),
                ("if", ">", 1, -(left + right), left * right + 1, ("-", "x", 3), 0),
            ),
            (left + 7) * (left - 3) + (right + 7) * (right - 3),
        ),
        (
            "squareminus",
            n - 2,
            ("if", "==", 1, -2 * center, center**2 - k * (k + 1), 1000000, -7),
            -7 * (n - 2),
        ),
        (
            "squareplus",
            n,
            ("if", "!=", 1, -2 * center - 1, center * (center + 1) - k**2,
             ("-", 17, square), 1000000),
            17 * n - (n - 1) * n * (2 * n - 1) // 6,
        ),
        (
            "tightgap",
            n - 3,
            ("if", "<", scale, -scale * (2 * r + 1), scale * r * (r + 1) - 1,
             ("-", square, 1), 0),
            r**2 + (r + 1)**2 - 2,
        ),
        (
            "uppercut",
            n,
            (
                "if", "==", 1, -2 * last, last**2 - 1, ("+", "x", 1),
                ("if", ">=", -1, 2 * last, -(last**2), -9, 0),
            ),
            last - 9,
        ),
        (
            "singleton",
            1,
            ("if", ">", 1, -(10**30), 1, -1000000, 1000000),
            -1000000,
        ),
    )
