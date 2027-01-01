"""Squared rounded quantities with an index-dependent multiplier."""


def cases():
    limit = 10**15
    rate = 10**6
    half = limit // 2

    def row(n, a, b, d, xy2=rate, xy=0, x2y=0):
        return n, a, b, d, (0, 0, 0, 0, xy, 0, 0, x2y, xy2, 0)

    return (
        # Largest possible slopes, then zeros with nonzero weights on both sides.
        row(limit, limit, -limit, 1),
        row(limit, -limit, limit, 1, -rate),
        row(limit, half, -limit, 1),
        row(limit, -half, limit, 1, -rate),

        # Cross zero well inside the interval, with and without rounding.
        row(limit, 2, -limit, 1),
        row(limit, -2, limit, 1),
        row(limit, 7, -7 * 10**14, 13),
        row(limit, -7, 7 * 10**14, 13),

        # Force a two-word dividend immediately around the reversal threshold.
        row(limit, half - 1, -limit, limit),
        row(limit, half, -limit, limit),
        row(limit, half + 1, -limit, limit),
        row(limit, 498454011879264, -limit, 806515533049393),
        row(limit, -498454011879264, limit, 806515533049393, -rate),

        # Bracket the power-sum cutoff and the 62-bit product n*(n-1).
        row(2**20, 2**30, -(2**49), 1),
        row(2**20 + 1, -(2**30), 2**49, 1),
        row(2**31, 3, -3 * 2**30, 5),
        row(2**31 + 1, 3, -3 * 2**30, 5),

        # The first endpoint is just inside or outside the short-loop guard.
        row(8, 1024, -4096, 1),
        row(8, 1024, -4097, 1),

        # x*y*(y-x+2) cancels everywhere, then survives only at x=2.
        row(limit, limit - 1, -limit, limit, rate // 2, rate, -rate // 2),
        row(limit, limit - 1, 2 - limit, limit, rate // 2, rate, -rate // 2),

        # The linear strip coefficient vanishes. Only the second run reaches y=2.
        row(limit, 1, 0, half, -rate, rate),
        row(limit, 1, 1, half, -rate, rate),

        # Only the last position has a negative height.
        row(limit, -1, limit - 2, 1, -rate),
    )
