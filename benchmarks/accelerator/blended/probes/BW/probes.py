"""Small exact tests for sums over a rounded line."""


def probes():
    n = 10**15
    m = n // 3
    k = 10**28
    return (
        # The repeated root hits only the last, incomplete level of three.
        (n, -1, -1, 3,
         ("if", "y", "==", 1, 2*m+2, (m+1)**2,
          ("*", "x", ("*", "x", "x")), ("*", "y", ("*", "y", "y")))),
        # Adjacent roots -3 and -2 share a cut on a descending staircase.
        (19, -2, 5, 3,
         ("if", "y", "!=", -1, -5, -6, ("-", 17, "y"), ("*", "x", "y"))),
        # The line skips root 2 but reaches 5 once. Test x at that singleton.
        (11, 7, -4, 3,
         ("if", "y", "==", 1, -7, 10, ("if", "x", "<", 0, 1, -3, 4, -7), 1)),
        # The factors split at different cuts. Their product must not leak left.
        (28, 3, -15, 4,
         ("if", "x", "<=", 1, -26, 69,
          ("*", ("if", "x", "<", 0, 1, -12, "x", ("-", 3, "y")),
           ("if", "y", ">", 0, 1, -2, ("*", "x", "y"), ("*", "y", "y"))),
          ("-", 7, "x"))),
        # A negative fraction floors to -1 everywhere. Ignore the opposite arm.
        (9, 0, -1, n,
         ("if", "y", "==", 1, 2, 1, ("-", 7, ("*", "x", "x")),
          ("if", "x", "==", 1, -6, 9, -10000, 10000))),
        # The maximum is one above zero. The slope is integral, the offset is not.
        (12, -9, -1, 3,
         ("if", "x", ">=", -k, 10*k, 1-25*k, ("-", 1, "y"), "x")),
    )
