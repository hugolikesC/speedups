"""Products with one missing endpoint in a quadratic condition."""


def cases():
    # The double root at zero is excluded. The second test picks 0 and 1.
    n = 10**15
    first = ("*", ("if", "!=", 10**30, 0, 0, 3, -7),
                  ("if", "<=", 1, -1, 0, 11, -2))
    first_total = -7 * 11 + 3 * 11 + (n - 2) * 3 * (-2)

    # (x - m)(x - n) is positive before m. The root n lies outside.
    # The negative square -(x - m)^2 selects only the final index m.
    size = 10**9
    m = size - 1
    final = ("*", ("if", ">", 1, -m - size, m * size, -4, 17),
                  ("if", ">=", -1, 2 * m, -m * m, 9, 5))
    final_total = m * (-4) * 5 + 17 * 9

    # x(1 - 2x) excludes zero. With y = last - x, y(2y - 1)
    # excludes last. Each extra root lies half a step inside the range.
    count = 700_000_000_000_003
    last = count - 1
    opposite = ("*", ("if", "<", -2, 1, 0, 6, -5),
                     ("if", ">", 2, 1 - 4 * last, last * (2 * last - 1), 7, -13))
    opposite_total = -5 * 7 + (count - 2) * 6 * 7 + 6 * (-13)

    return (("firstpair", n, first, first_total),
            ("sharedlast", size, final, final_total),
            ("oppositeends", count, opposite, opposite_total))
