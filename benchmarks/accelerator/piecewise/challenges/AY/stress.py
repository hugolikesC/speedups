"""Coincident changes in independent and nested integer cost tests."""


def cases():
    end = 10**15
    t = end - 2
    k = end - 1
    middle = end // 2
    joint = end // 3
    left, right = joint - 23, joint + 18
    a, b = end // 4, 3 * end // 4
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)

    return (
        (
            "origin",
            1,
            ("if", "==", 1, 0, 0, ("if", ">=", 0, -1, 0, -11, 27), 500),
            -11,
        ),
        (
            "touching",
            12,
            ("*", ("if", "<=", 1, -8, 12, 3, 0),
             ("if", "<=", 1, -16, 60, -7, 0)),
            -21,
        ),
        (
            "neighbours",
            end,
            ("if", "<=", 1, -(2 * t + 1), t * (t + 1),
             ("if", "<", 0, 1, -(t + 1), square, ("-", -5, "x")), 0),
            t * t - (t + 1) - 5,
        ),
        (
            "tangent",
            end,
            ("+", ("if", ">=", -1, 2 * k, -k * k, eighth, -2),
             ("if", "!=", 1, -2 * k, k * k, 2, 5)),
            k**8 + 5,
        ),
        (
            "rounding",
            end,
            ("*", ("if", ">", 0, end, 1 - end * middle, ("+", "x", 1), 4),
             ("if", "<=", 1, 0, 1 - middle * middle, 3, -2)),
            12 * middle - (end * (end + 1) - middle * (middle + 1)),
        ),
        (
            "junction",
            end - 3,
            ("if", "<", 1, -(left + joint), left * joint, 8,
             ("if", "<", 1, -(joint + right), joint * right, -11,
              ("if", "==", 0, 1, -joint, 99, -3))),
            22 * 8 - 17 * 11 + 99 - 3 * (end - 3 - 40),
        ),
        (
            "pairedrims",
            end - 17,
            ("*", ("if", "<=", 1, -(a + b), a * b, 2, 1),
             ("if", ">", -2, 2 * (a + b), -2 * a * b, -4, 3)),
            3 * (end - 17 - (b - a + 1)) - 8 * (b - a - 1) + 12,
        ),
        (
            "excluded",
            end,
            ("if", "==", 1, -2 * end, end * end, -1000000,
             ("if", "<=", 1, 1 - 2 * end, end * (end - 1), -17, square)),
            (end - 2) * (end - 1) * (2 * end - 3) // 6 - 17,
        ),
    )
