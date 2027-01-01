"""Cases for signed floor bands and packed polynomial differences."""


def _product(items):
    if len(items) == 1:
        return items[0]
    k = len(items) // 2
    return ("*", _product(items[:k]), _product(items[k:]))


def probes():
    # The gently falling line stays at -10000, exactly the substitution
    # limit. The 79-node tree changes sign after four of nine positions.
    switch = ("if", "x", "<", 0, 1, -4, "y", 10000)
    saturated = (9, -1, -99992, 10, ("*", _product((10000,) * 38), switch))

    # At -10001 the level still determines the test, but y remains symbolic.
    # The packed value of xy-1 has bit length exactly 2700.
    mixed = ("-", ("*", "x", "y"), 1)
    flat = (5, 1, -50005, 5,
            ("if", "y", "!=", 1, 20002, 10001**2, 9, mixed))

    # A reversed floor sequence jumps over -3 but reaches -12 at x=5.
    cube = ("*", "y", ("*", "y", "y"))
    skipped = (11, -7, 1, 3, ("if", "y", "==", 1, 15, 36, cube, -1))

    # Only root 4 of -(2x-5)(x-4) is integral. Its exit at x=5
    # coincides with the first y >= 3. Both merge cursors must advance.
    left = ("if", "x", "!=", -2, 13, -20, ("+", "x", 2), ("-", 3, "y"))
    right = ("if", "y", ">=", 0, 1, -3, ("*", "y", "y"), ("*", "x", "y"))
    aligned = (15, 2, -1, 3, ("*", left, right))

    # Strict comparison isolates y=-t, reached at t-1 and t. The cubic
    # contributes -t squared and zero on these two positions.
    n = 10**15
    t = n - 2
    cost = ("*", ("+", "x", "y"), ("*", "y", "y"))
    plateau = (n, 1-n, -t, n, ("if", "y", "<", 1, 2*t, t*t-1, cost, 0))

    # Discriminant h squared minus four. Only the endpoints use x squared
    # minus one, whose packed bit length is exactly 1080.
    h = 10**12 + 7
    square = ("-", ("*", "x", "x"), 1)
    ends = (h+1, 0, 0, 1, ("if", "x", ">", 1, -h, 1, square, ("-", "x", 1)))
    return saturated, flat, skipped, aligned, plateau, ends
