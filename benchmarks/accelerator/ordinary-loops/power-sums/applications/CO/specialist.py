"""Count ordered trigger placements with two constant-size moment calculations."""


def _placements(start, stop, step):
    n = len(range(start, stop, step))
    # For z = length - 1, c is twice its mean and v is twelve times
    # its variance. Squared deviations sum to n*(n**2 - 1)*step**2/12.
    # Symmetry makes the first and third centered moments vanish.
    c = 2 * (start - 1) + (n - 1) * step
    v = (n * n - 1) * step * step

    # A pair has z**2 + z placements and a triple has z**3 - z.
    # Expanding about c/2 gives the exact integer sums below. The
    # factor n also makes both sums zero for an empty sweep.
    square = c * c
    pairs = n * (3 * (square + 2 * c) + v) // 12
    triples = n * c * (square + v - 4) // 8
    return pairs, triples


def total(x_start, x_stop, x_step, y_start, y_stop, y_step):
    # The fifth trigger joins one pair or the other. All choices on
    # separate channels are independent, including their gate lengths.
    xp, xt = _placements(x_start, x_stop, x_step)
    yp, yt = _placements(y_start, y_stop, y_step)
    return xt * yp + xp * yt
