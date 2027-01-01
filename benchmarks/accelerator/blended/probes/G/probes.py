"""Focused cases for exact interval sums on rounded lines."""


def probes():
    # Eight positions share y = -1. Collapsing this decreasing line to
    # a constant is exact at n = d, including the strict comparison.
    step = ("if", "y", ">", 0, -1, -1, ("*", "y", "y"), ("-", "x", "y"))
    flat = (8, -1, -1, 8, step)

    # Extending the same line by one position hits -2. The last cost is
    # now 4, so the answer changes from 36 to 40.
    first_drop = (9, -1, -1, 8, step)

    # Descending levels skip the root 4 but hit -2 at x = 4. The two
    # boundaries of the skipped root coincide. Only 4 - (-2) survives.
    hit = ("if", "y", "==", 1, -2, -8, ("-", "x", "y"), 0)
    skipped = (14, -5, 16, 2, hit)

    # (2y+1)^2 has a real zero but no integer zero. The inner complement
    # test leaves adjacent x roots 5 and 6, contributing 8 and 7.
    adjacent = ("if", "x", "!=", 1, -11, 30, 0, ("-", 7, "y"))
    empty_band = (12, 2, -12, 3, ("if", "y", "<=", 4, 4, 1, -99, adjacent))

    # Both operands change at x = 8. Only the second changes at 15.
    # The first switches from affine to quadratic before multiplication.
    square_diff = ("*", ("-", "x", "y"), ("+", "x", "y"))
    left = ("if", "x", ">", 0, 1, -7, square_diff, ("+", "y", 2))
    right = ("if", "y", "<", 1, -9, 14, ("-", 2, "y"), ("+", "x", 5))
    merge = (23, 3, -8, 5, ("*", left, right))

    # The concave square reaches zero at y = -k, exactly at x = n-3,n-2.
    # Subtracting large cubic prefixes must retain both contributions.
    n = 10**15
    k = n//2 - 1
    price = ("*", ("*", "x", "x"), "y")
    late = (n, -1, 0, 2, ("if", "y", ">=", -1, -2*k, -k*k, price, 0))

    return flat, first_drop, skipped, empty_band, merge, late
