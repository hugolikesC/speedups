"""Strict pricing tests with consecutive integer roots."""


def cases():
    n = 10**15
    r = n - 3
    # The first test excludes r and r+1, the second r+1 and r+2.
    # Only the middle one of these last three slots fails both tests.
    overlap = ("*",
               ("if", ">", 1, -2*r-1, r*(r+1), 5, -7),
               ("if", "<", -1, 2*r+3, -(r+1)*(r+2), -3, 11))
    total = -15*(n-3) + 21 - 77 + 55

    m = 10**9
    scale = 10**12
    # Roots -1 and 0 straddle the start, m-1 and m straddle the stop.
    # The first and last slots each lose a different ordinary charge.
    clipped = ("*",
               ("if", ">", 10**30, 10**30, 0, 1000000, -1000000),
               ("if", "<", -scale, scale*(2*m-1), -scale*m*(m-1), 997, -13))
    boundary = 1000000 * (-997 + 997*(m-2) - 13)

    k = 2**48
    size = 2*k + 1
    # No integer lies strictly between k and k+1. The second test
    # rejects just the next two slots, k+2 and k+3.
    gap = ("*",
           ("if", "<", 11, -11*(2*k+1), 11*k*(k+1), 999983, -4),
           ("if", ">", 1, -2*k-5, (k+2)*(k+3), 6, -9))
    empty_band = -4 * (6*(size-2) - 18)

    return (("overlap", n, overlap, total),
            ("clipped", m, clipped, boundary),
            ("gap", size, gap, empty_band))
