"""Compute a rectangular image's (6, 6) moment from two centred sums.

The generated side lengths and coordinate magnitudes are below 2**22.
Thus the sum of x**6 * y**6 over the image is below 2**308. The number
of integer operations is fixed regardless of the number of pixels.
"""


def _sixths(start, stop):
    """Sum sixth powers on a signed half-open interval."""
    n = stop - start
    if n <= 0:
        return 0

    # Write 2*x = c + k with c = start + stop - 1. The offsets k run
    # from 1-n to n-1 by twos, so their odd moments vanish. For odd p,
    # summing (k+1)**p - (k-1)**p telescopes to 2*n**p. Expanding for
    # p = 3, 5, 7 gives these averages, with d = n**2 - 1.
    #   mean(k**2) = d/3
    #   mean(k**4) = d*(3*d - 4)/15
    #   mean(k**6) = d*(3*d*(d - 4) + 16)/21
    d = n * n - 1
    z = (start + stop - 1) ** 2

    # Expand (c+k)**6 and collect the terms containing c**2 = z.
    centred = z * (z * (z + 5 * d) + d * (3 * d - 4))
    spread = d * (3 * d * (d - 4) + 16)
    return n * (21 * centred + spread) // (21 * 64)


def total(left, right, top, bottom):
    # Each column pairs with every row, so the two sums factor.
    return _sixths(left, right) * _sixths(top, bottom)
