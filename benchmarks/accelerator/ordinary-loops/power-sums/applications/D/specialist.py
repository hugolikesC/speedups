"""Sum squared timestamp errors by centering the interval at its midpoint.

The operation count is fixed. For up to 10**13 generated timestamps each
absolute error is below 10**13, so the numerator is at most 12 * 10**39.
Python integers preserve it exactly.
"""


def total(start, stop, reference):
    n = stop - start
    if n <= 0:
        return 0

    # Twice the error at index j is twice_mean + (2*j - (n - 1)).
    # The centered terms cancel in pairs. Their squares sum to n*(n*n-1)/3
    # by the sums of j and j*j for 0 <= j < n. Undoing the doubling
    # contributes another factor of four to the denominator. Divide only
    # at the end so that half-integer midpoints lose no precision.
    twice_mean = start + stop - 1 - 2 * reference
    return n * (3 * twice_mean * twice_mean + n * n - 1) // 12
