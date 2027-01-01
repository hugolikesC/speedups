"""Sum eighth powers of signed probe offsets with two endpoint evaluations."""


def _scaled_prefix(x):
    # Write A_j(x) = (2*x - 1) * (x*(x - 1))**j. For j = 1 through 4
    # their forward differences, in order, are
    #   6*x**2
    #   10*x**4 + 2*x**2
    #   14*x**6 + 10*x**4
    #   18*x**8 + 28*x**6 + 2*x**4
    # Thus 5*A_4 - 10*A_3 + 9*A_2 - 3*A_1 advances by exactly 90*x**8
    # for every integer x, including negative offsets.
    z = x * (x - 1)
    return (2 * x - 1) * z * (((5 * z - 10) * z + 9) * z - 3)


def total(start, stop, reference):
    """Telescope over the half-open sweep in a fixed number of integer operations."""
    if start >= stop:
        return 0
    left = _scaled_prefix(start - reference)
    right = _scaled_prefix(stop - reference)
    return (right - left) // 90
