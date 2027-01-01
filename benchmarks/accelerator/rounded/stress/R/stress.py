"""Each rounded quantity changes exactly once near the denominator limit."""


def cases():
    limit = 10**15

    # Only x = 16 reaches the denominator. Its surcharge is 5 - 48 + 512 - 1.
    c = (2, 0, 5, 0, -3, 0, 0, 2, 0, -1)
    closing = ("closing", (17, 3, limit - 48, limit, c), 502)

    # At x = 0 the quotient is exactly -1, then it floors to -2.
    # The charge is 4 once, then 4*x - 10 for x from 1 through 22.
    d = limit - 1
    c = (0, 0, -7, 0, 0, 0, 0, 0, 1, 3)
    debit = ("debit", (23, -1, -d, d, c), 796)

    # The quotient is -1 below k and zero from k onwards.
    # Add 2 + 23*x - 3*x*x on that prefix to the baseline x**3 - 7*x.
    n = limit
    k = n // 2 + 3
    c = (0, -7, 13, 0, -17, 4, 1, 3, 6, -11)
    full = n * (n - 1) // 2
    prefix = k * (k - 1) // 2
    answer = full**2 - 7 * full + 2 * k + 23 * prefix - prefix * (2 * k - 1)
    crossing = ("crossing", (n, 1, -k, limit - 13, c), answer)

    # The final two numerators straddle 2*d by one on either side.
    # (y-1)*(x*x + 3*x*y - 2*y*y + 7) vanishes until y reaches two.
    d = limit - 3
    last = (d + 1) // 2
    c = (-7, 0, 7, -1, -3, 2, 0, 1, 3, -2)
    straddle = ("straddle", (last + 1, 2, d, d, c), last**2 + 6 * last - 1)

    return closing, debit, crossing, straddle
