"""Products of short conditional charges over indices zero and one."""


def cases():
    # The factors have disjoint support. Values are 7 * 0 and 0 * -11.
    disjoint = ("*", ("if", "<=", 0, 1, 0, 7, 0),
                     ("if", ">", 0, 1, 0, -11, 0))

    # Both indices select the same varying left branch. Values are -51 and 46.
    roots = ("*", ("if", "==", 1, -1, 0, ("-", 3, "x"), 101),
                  ("if", "!=", 1, -2, 1, -17, ("+", "x", 22)))

    # At one the guards evaluate to zero and -1 despite large coefficients.
    # Values are 999998000001 and -999998000000.
    m = 10**30
    cancellation = ("*", ("if", "<", m, 1 - m, -1, 999_999, 1_000_000),
                         ("if", ">=", -m, m - 2, 1, 999_999, -999_998))

    return (("disjoint", disjoint, 0),
            ("roots", roots, -5),
            ("cancellation", cancellation, 1))
