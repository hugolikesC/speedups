"""Cost rules whose integer roots meet either end of the requested range."""


def cases():
    n = 10**15
    near = n - 1
    count = n - 7
    width = n - 89
    pivot = width // 3
    after = width - 1 - pivot
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    return (
        (
            "empty",
            0,
            ("if", "<=", 1, 0, 0, -999999, 11),
            0,
        ),
        (
            "onlyzero",
            1,
            ("if", ">", -1, 1, 0, 101, -29),
            -29,
        ),
        (
            "fences",
            n,
            ("if", "==", 1, -n, 0, -13, ("+", "x", 2)),
            n * (n - 1) // 2 + 2 * (n - 1) - 13,
        ),
        (
            "scaled",
            near,
            ("*", ("if", "<=", n, -n * near, 0, -3, 7),
             ("if", "!=", -n, n * near, 0, ("+", ("*", 2, "x"), 1), 11)),
            -3 * (near * near + 10),
        ),
        (
            "firstpair",
            count,
            ("if", "<=", 10**30, -(10**30), 0,
             ("if", "==", 0, 1, 0, -999983, 150), ("-", "x", 7)),
            count * (count - 1) // 2 - 7 * count + 13 - 999983 + 150,
        ),
        (
            "lastpair",
            n,
            ("if", ">=", -1, 2 * n - 1, -n * (n - 1), ("*", fourth, fourth), -5),
            (n - 1)**8 - 5 * (n - 1),
        ),
        (
            "split",
            width,
            ("if", "<", 1, -pivot, 0, ("+", "x", 3),
             ("if", "<", 1, -pivot - width, pivot * width, ("-", 5, "x"),
              ("if", "==", 0, 1, 0, 23, -11))),
            (23 - 11 + pivot * (pivot - 1) // 2 + 3 * (pivot - 1)
             + 5 * after - (width + pivot) * after // 2),
        ),
        (
            "tangencies",
            n,
            ("if", "!=", 1, -2 * n, n * n,
             ("if", "==", 1, 0, 0, -4, ("*", square, "x")), 1000000),
            (n * (n - 1) // 2)**2 - 4,
        ),
    )
