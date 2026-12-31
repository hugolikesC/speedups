"""Pairs of rate schedules whose active periods share exactly three slots."""


def cases():
    n = 10**15
    m = n // 2
    # The closed band [0, m+1] meets the open band (m-2, n) at
    # m-1, m and m+1. Every slot has at least one active rate.
    first = ("if", "<=", 1, -m - 1, 0, -7, 3)
    second = ("if", "<", 1, -(m - 2 + n), (m - 2) * n, 5, 11)
    total = -77 * (m - 1) - 35 * 3 + 15 * (m - 2)
    crossing = ("crossing", n, ("*", first, second), total)

    n = 10**9 + 7
    k = n // 2
    # The roots at +/- 2.5 leave just 0, 1 and 2 in the first band.
    # All three lie in [0, k], followed by k-2 second-only slots.
    first = ("if", "<", 4, 0, -25, -11, 2)
    second = ("if", ">=", -1, k, 0, -13, 5)
    total = 143 * 3 - 26 * (k - 2) + 10 * (n - k - 1)
    nested = ("nested", n, ("*", first, second), total)

    n = 10**15 - 1
    # The first rate applies outside [n-12, n-4]. The second applies
    # on [n-8, n-1]. In order there are n-12 first only, four neither,
    # five second only and three together at the end.
    a, b, c, d = n - 12, n - 4, n - 8, n - 1
    first = ("if", ">", 1, -a - b, a * b, 1000000, -999999)
    second = ("if", ">=", -1, c + d, -c * d, -1000000, 999998)
    total = ((n - 12) * 1000000 * 999998 - 4 * 999999 * 999998
             + 5 * 999999 * 1000000 - 3 * 1000000 * 1000000)
    closing = ("closing", n, ("*", first, second), total)
    return crossing, nested, closing
