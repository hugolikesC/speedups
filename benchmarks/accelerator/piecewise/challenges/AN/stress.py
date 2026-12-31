"""Each cost is nonzero at index -1 and zero at every smaller integer."""


def cases():
    n = 10**15
    scale = 10**30
    last = n - 1
    stop = n - 2
    r = n - 17
    gap = n // 2
    peak = n - 4
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    return (
        (
            "empty",
            0,
            ("if", "==", 0, -1, -1, -8, 0),
            0,
        ),
        (
            "singleton",
            1,
            ("if", "<", scale, scale, -1, ("+", 7, ("*", 3, "x")), 0),
            7,
        ),
        (
            "farroot",
            n,
            ("if", "==", n, n * (1 - last), -n * last, ("-", square, 5), 0),
            last**2 - 5,
        ),
        (
            "strictspan",
            n - 1,
            ("if", ">", -1, stop - 2, 2 * stop, ("+", ("*", 2, "x"), 5), 0),
            stop * (stop + 4),
        ),
        (
            "tilted",
            n,
            (
                "if", "<=", n, n * (1 - r) + 1, -n * r,
                ("*", ("+", "x", 2), ("+", "x", 2)), 0,
            ),
            (r + 1) * (r + 2) * (2 * r + 3) // 6 - 1,
        ),
        (
            "onegap",
            stop,
            (
                "if", ">=", 0, 1, 1,
                ("if", "!=", 1, -2 * gap, gap**2, ("-", 2, "x"), 0),
                0,
            ),
            2 * stop - stop * (stop - 1) // 2 - (2 - gap),
        ),
        (
            "islands",
            peak + 1,
            (
                "+",
                ("if", "<", scale // 2, scale, scale // 2 - 1, -999999, 0),
                ("if", "==", 1, -2 * peak, peak**2, eighth, 0),
            ),
            peak**8,
        ),
        (
            "twolimits",
            n,
            (
                "if", "==", 1, 1 - n, -n, 1000000,
                ("if", "<", 1, 1 - n, -n, ("-", 1, ("*", 3, "x")), 0),
            ),
            n - 3 * n * (n - 1) // 2,
        ),
    )
