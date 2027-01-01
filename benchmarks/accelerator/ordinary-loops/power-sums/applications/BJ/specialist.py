"""Sum a descending scan's seventh moment by symmetry about its midpoint."""


def total(first, stop, origin, intensity):
    """Expand the seventh power with a fixed number of integer operations.

    There are n ticks from first down to stop + 1. Twice each displacement
    is c + x, where c is twice the midpoint displacement and x runs from
    n - 1 to 1 - n in steps of -2. Every odd power of x cancels in pairs.
    Doubling represents half-tick midpoints exactly for even sample counts.
    """
    n = first - stop
    c = first + stop + 1 - 2 * origin
    if n <= 0 or c == 0:
        return 0

    # With q = n**2 - 1, the means of x**2, x**4 and x**6 are respectively
    # q/3, q*(3*n**2 - 7)/15 and q*(3*n**4 - 18*n**2 + 31)/21.
    # Multiply by n to verify them by induction. Increasing n by two adds
    # just the two endpoints at plus and minus (n + 1) to the old sequence.
    n2 = n * n
    q = n2 - 1
    c2 = c * c
    # The even terms have binomial coefficients 1, 21, 35 and 7.
    # Factor out n*c and multiply by 3 to clear the remaining denominators.
    factor = (3 * c2 + 21 * q) * c2 + 7 * q * (3 * n2 - 7)
    factor = factor * c2 + q * ((3 * n2 - 18) * n2 + 31)
    return intensity * (n * c * factor // (3 * 2**7))
