"""Large schedules with empty discount windows and exact square boundaries."""


def cases():
    # Consecutive roots k and k+1 give discriminant one. No integer is
    # strictly between them, while both endpoints earn the inclusive rate.
    n = 10**15
    k = n - 2
    roots = (1, -2 * k - 1, k * (k + 1))
    adjacent = ("*", ("if", "<", *roots, 19, -7),
                     ("if", "<=", *roots, 5, 2))
    first = -7 * (2 * 5 + (n - 2) * 2)

    # (4x-h)^2 - 1 has discriminant 64 but roots m+1/4 and m+3/4.
    # The inclusive window misses every tick. Only tick m satisfies
    # the second test because the negative square vanishes there.
    length = 10**13 + 37
    m = 10**12 + 5
    h = 4 * m + 2
    quarters = ("*", ("if", "<=", 16, -8 * h, h * h - 1, 4, -1000000),
                     ("if", ">=", -1, 2 * m, -m * m, -9, 3))
    second = -1000000 * (3 * (length - 1) - 9)

    # Both windows are nonempty but have empty intersection. Tick r
    # pays 13 times 2. The next square already exceeds r squared plus one.
    stop = 10**15 - 17
    r = 987654321012345
    square = r * r
    handoff = ("*", ("if", "<=", 1, 0, -square, 13, -4),
                    ("if", ">=", 1, 0, -square - 1, 9, 2))
    third = (r + 1) * 26 - (stop - r - 1) * 36

    return (("adjacent", n, adjacent, first),
            ("quarters", length, quarters, second),
            ("handoff", stop, handoff, third))
