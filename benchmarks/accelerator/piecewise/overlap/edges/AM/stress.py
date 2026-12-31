"""Paired adjustments on the same window with opposite quadratic signs."""


def cases():
    # Both tests include the roots at a quarter and three quarters.
    # The window pays 7*(-13) at n/2 + 1 positions and the rest pay 2*5.
    n = 10**9
    c = (n // 4) * (3 * n // 4)
    inclusive = ("*", ("if", "<=", 1, -n, c, 7, 2),
                      ("if", ">=", -1, n, -c, -13, 5))
    total = -91 * (n // 2 + 1) + 10 * (n // 2 - 1)

    # The roots are m-4 and m-2. Strict tests admit only m-3.
    # One charge is 999999*(-1000000). The other m-1 products are (-3)*2.
    m = 10**15
    b, c = 2 * m - 6, (m - 4) * (m - 2)
    strict = ("*", ("if", "<", 1, -b, c, 999999, -3),
                   ("if", ">", -1, b, -c, -1000000, 2))
    single = -999999000000 - 6 * (m - 1)

    # (2*x+1)*(2*x-2*k-1) has roots -1/2 and k+1/2, neither integral.
    # Both tests select 0 through k. Six positions remain after clipping.
    k = 10**12
    clipped = ("*", ("if", "<", 4, -4*k, -2*k-1, 11, -9),
                    ("if", ">=", -4, 4*k, 2*k+1, -11, 9))
    credit = -121 * (k + 1) - 81 * 6

    return (
        ("inclusive", n, inclusive, total),
        ("singleton", m, strict, single),
        ("clipped", k + 7, clipped, credit),
    )
