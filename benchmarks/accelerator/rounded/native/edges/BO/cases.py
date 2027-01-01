"""Empty and single-position totals with signed, bounded inputs."""


def cases():
    high, m = 10**15, 10**6
    full = (m,) * 10
    signed = (m, -m, -m, m, -m, m, -m, m, -m, -m)
    linear = (-m, m, m, -m, 0, 0, m, 0, 0, 0)
    pure_x = (-m, m, 0, -m, 0, 0, m, 0, 0, 0)
    mixed_x = (0, m, 0, -m, m, 0, m, -m, m, 0)
    square = (m, 0, m, 0, 0, -m, 0, 0, 0, 0)
    cube = (0, 0, -m, 0, 0, 0, 0, 0, 0, m)
    d = high // 4096 - 1
    edge = 4096 * d
    scale = high // (1 << 31)
    pivot = scale * (1 << 31)
    slope, offset = 1 << 20, 1 << 39

    return (
        # Empty lines skip both endpoint checks and all arithmetic.
        (0, -high, -high, 1, full),
        (0, high, high, high, signed),
        (0, high, 1 - high, high - 1, linear),
        (0, -high, high, 1, pure_x),

        # Full-size cubic terms and floors on either side of zero.
        (1, high, high, 1, full),
        (1, -high, -high, 1, full),
        (1, high - 1, 1 - high, high, full),
        (1, -high, high - 1, high, signed),

        # The direct guard tests numerators. The positive outer neighbor
        # still rounds to 4096 while the negative one rounds to -4097.
        (1, high, edge - 1, d, full),
        (1, high, edge, d, full),
        (1, high, edge + 1, d, full),
        (1, -high, 1 - edge, d, signed),
        (1, -high, -edge, d, signed),
        (1, -high, -edge - 1, d, signed),

        # The signed numerators q*(q-1) straddle the 62-bit cutoff.
        (1, high, pivot, scale, square),
        (1, high, -pivot, scale, square),

        # Both signs force an extra floor-count step at the small limits.
        # Crossing either limit moves the calculation to the general path.
        (1, slope, offset, 3, linear),
        (1, -slope, -offset, 3, linear),
        (1, slope + 1, -offset, 3, linear),
        (1, -slope, offset + 1, 3, linear),

        # Factors containing x vanish. The final two polynomials have
        # zero constant strip weight despite nonzero higher moments.
        (1, high, -high, 1, pure_x),
        (1, -high, high, 1, mixed_x),
        (1, high - 2, -high, 3, cube),
        (1, -high, high, 1, square),
    )
