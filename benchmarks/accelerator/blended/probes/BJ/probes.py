"""Regression cases for signed floor lines and changes of polynomial."""


def probes():
    # The three-point path sees y = 0, -1, -3. The middle division is exact.
    tiny = ("if", "y", ">=", 0, 1, 1, ("-", "x", "y"), ("*", "y", "y"))

    # A decreasing numerator stays within one negative floor level.
    # The repeated root must use that level, not the raw intercept.
    part = ("-", "x", "y")
    flat = ("if", "y", "==", 1, 2, 1, ("*", part, ("*", part, part)), -7)

    # The descent from 7 to 4 joins two isolated roots into one run.
    # The next jump from 1 to -2 skips both roots of y*(y+1).
    joined = ("if", "y", "==", 1, -11, 28, "x", 0)
    skipped = ("if", "y", "!=", 1, 1, 0, "y", 999)
    jumps = ("+", joined, skipped)

    # Only 5 is integral among the roots of (2*x-3)*(x-5).
    # The y threshold also cuts at 5. Multiplication merges both plans.
    select = ("if", "x", "==", 2, -13, 15, ("+", "x", 3), "y")
    unit = ("+", 1, ("-", "x", "y"))
    rate = ("if", "y", "<=", 0, 1, 0, ("*", unit, unit), ("*", "x", "y"))
    merged = ("*", select, rate)

    # A one-unit change at the vertex makes a strict inequality true
    # only at 50. The unmodified square never passes the same test.
    m = 10**26
    inactive = ("if", "x", "<", m, -100*m, 2500*m, 8, 0)
    valley = ("if", "x", "<", m, -100*m, 2500*m - 1, "y", inactive)

    # y = -floor(x/2) reaches -k only on the last two days.
    # Their x*y*y contributions total (2*n-3)*k*k.
    n = 10**15
    k = n // 2 - 1
    last = ("if", "y", ">", 1, 2*k, k*k, 0, ("*", "x", ("*", "y", "y")))

    return (
        (3, -7, 2, 5, tiny),
        (17, -1, -2, 19, flat),
        (20, -11, 39, 4, jumps),
        (23, 1, -1, 4, merged),
        (97, 5, -10, 7, valley),
        (n, -1, 1, 2, last),
    )
