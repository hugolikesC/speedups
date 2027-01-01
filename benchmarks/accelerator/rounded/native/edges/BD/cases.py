"""Mixed register widths and exact cancellation in signed floor sums."""


def cases():
    cap = 10**15
    t = 1 << 31
    rows = []

    # A single square lands immediately below or exactly at the promotion
    # threshold. Negative heights can already widen the moment numerator.
    for sign in (1, -1):
        for discount in (1, 0):
            c = (-sign * discount, 0, 0, 0, 0, sign, 0, 0, 0, 0)
            rows.append((1, 0, sign * t, 1, c))

    # (y - slope*x)**3 vanishes. Straddle the x cubed sum threshold,
    # the short moment path and the threshold for the doubled x sum.
    for edge, slope in ((1 << 16, 1), (1 << 20, -1), (t, 1)):
        c = (0, 0, 0, 0, 0, 0, -slope, 3, -3 * slope, 1)
        for n in (edge, edge + 1):
            rows.append((n, slope, 0, 1, c))

    # The strip at j has weight 6*scale*(x + f*j)**2 + bias.
    # On the first reflection m + f*k vanishes. The new constant is
    # bias before the sign reversal. Both linear terms cancel.
    for m, a, b, d, f, large, residual in (
        (cap - 2, 1, 2, 2, -2, 83333, 0),
        (cap - 1, -1, 0, 3, 3, 37037, 0),
        (4 * 10**14, 25 * 10**13 - 1, 9 * 10**14, 5 * 10**14, -2, 83333, 1),
        (6 * 10**14, 1 - 3 * 10**14, 3 * 10**14 - 1, 9 * 10**14, 3, 37037, 1),
    ):
        for scale, bias in ((1, 0), (-large, residual)):
            u = f * f * scale
            v = 6 * f * scale
            c = (0, 0, u + bias, 0, -v, -3 * u, 0, 6 * scale, v, 2 * u)
            rows.append((m + 1, a, b, d, c))

    # Very tall columns with tiny widths. Symmetry cancels large
    # intermediate terms, leaving zero or only the constant charge.
    q = cap // 7
    rows.extend((
        (8, 0, cap, 1, (0, 0, 0, 0, 0, -7, 0, 0, 2, 0)),
        (8, 2 * q, -7 * q, 1, (0, 0, 0, 0, 0, 0, 0, 0, 0, 1)),
        (9, 0, -cap, 1, (1, 0, 0, 0, 0, -4, 0, 0, 1, 0)),
    ))

    # Exercise a large integral slope, a large slope with a residual,
    # and a slowly shrinking sequence of mixed signed contributions.
    dense = (1, -10**6, 0, -1, 10**6, 1, -1, 0, -10**6, 10**6)
    rows.extend((
        (cap, -cap, 1, 1, dense),
        (cap, t * 444443 + 1, -cap, 444443, dense),
        (cap, 414213562373095, -1, cap, dense),
    ))
    return tuple(rows)
