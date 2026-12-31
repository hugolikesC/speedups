"""Exact totals for disappearing high-degree terms and narrow rate bands."""


def _gap(k):
    # x^8 - (x^4 - k)(x^4 + k) is the constant k^2.
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    return ("-", ("*", fourth, fourth), ("*", ("-", fourth, k), ("+", fourth, k)))


def cases():
    n = 10**15
    cap = 10**30
    u = n - 3
    last = n - 1
    j = n - 2
    middle = n // 2
    r = middle + 7
    square = ("*", "x", "x")
    return (
        (
            "firstcell", 1,
            ("if", "!=", 0, 0, 0, 87,
             ("if", "<", 0, 0, -cap, ("-", _gap(13), 170), 88)),
            -1,
        ),
        (
            "adjacent", n,
            ("if", "<", 1, -2*u-1, u*(u+1), 999999,
             ("if", "==", 1, -2*u-1, u*(u+1), _gap(1000000), -2)),
            2 * 10**12 - 2 * (n - 2),
        ),
        (
            "tangent", n,
            ("if", ">=", -1, 2*last, -last*last,
             ("-", ("*", 1000, _gap(1000000)), 1), -1),
            0,
        ),
        (
            "sliver", n,
            ("*",
             ("if", ">", 0, n, 1-n*j, _gap(17), 0),
             ("if", "<", 0, n, -1-n*j, -3, 0)),
            -867,
        ),
        (
            "halves", n - 1,
            ("if", "<", 0, 1, -middle, _gap(999999), ("-", 0, _gap(999999))),
            999998000001,
        ),
        (
            "needle", 37,
            ("if", "<=", cap//2, -cap, cap//2-1, _gap(29),
             ("-", square, ("+", "x", 3))),
            16273,
        ),
        (
            "uniform", n,
            ("if", "==", 1, -2*j, j*j+1, -999999,
             ("-", _gap(1000000), _gap(999999))),
            1999999 * n,
        ),
        (
            "crosscheck", n,
            ("-",
             ("if", "<=", 1, -r, 0, ("+", _gap(61), "x"), square),
             ("if", ">=", -1, r, 0, "x", ("-", square, 31))),
            3721 * (r + 1) + 31 * (n - r - 1),
        ),
    )
