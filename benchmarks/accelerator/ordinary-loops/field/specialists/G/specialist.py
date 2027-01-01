"""Sum the solid volume of nested open bins in cubic millimetres.

Subtracting the cavity cancels the cubic term. For a bin with dimensions
L, W, H and thickness t, the remainder is t times the area
L*W + 2*(H - t)*(L + W - 2*t). Each dimension changes linearly with
the bin index, so this area is quadratic. Sum its three coefficients
over the entire set with one exact division.
"""


def total(n, length, width, height, wall, length_step, width_step, height_step):
    if n <= 0:
        return 0

    span = length + width - 2 * wall
    rise = height - wall
    base = length * width + 2 * rise * span
    if n == 1:
        return wall * base

    span_step = length_step + width_step
    linear = (
        length * width_step + width * length_step
        + 2 * (rise * span_step + span * height_step)
    )
    quadratic = length_step * width_step + 2 * height_step * span_step

    # The sums of i and i squared share the factor n * (n - 1).
    correction = (n - 1) * (3 * linear + (2 * n - 1) * quadratic)
    return wall * n * (6 * base + correction) // 6
