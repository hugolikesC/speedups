"""Twelfth moment of a uniformly lit row from two polynomial evaluations.

Write F(x) for the scaled sum below. Its factorisation gives
F(-x-1) = -F(x), so F(x) - F(x-1) is even and has degree at most 12.
Matching this difference to 2730*x**12 at x = 0 through 6 determines
the identity everywhere, since both are degree at most six in x**2.

The two endpoints have magnitude below 2**43 for the supplied row sizes.
With t below 2**86 and the sum of absolute coefficients below 2**13,
even the sum of the two numerators fits in 600 bits.
"""


def _scaled_sum(x):
    t = x * (x + 1)
    poly = ((105*t - 525)*t + 1435)*t - 2360
    poly = (poly*t + 2073)*t - 691
    return t * (2*x + 1) * poly


def total(n, reference):
    # Deviations range from -reference through n - 1 - reference.
    # Subtracting F(-reference-1) adds F(reference), even for an axis
    # outside the row. The two terms cancel when the row is empty.
    return (_scaled_sum(n - 1 - reference) + _scaled_sum(reference)) // 2730
