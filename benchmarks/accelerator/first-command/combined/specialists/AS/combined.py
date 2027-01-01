"""Late tray-seconds and delivery charges for the bakery."""

from math import gcd, isqrt


def solve_curve(data):
    """Sum only orders completed strictly after the pickup deadline."""
    n, (_, _, a, b, c, charge, _) = data
    # The completion delay starts negative and increases. An integral
    # root means on time, so the first late order follows that root.
    start = (isqrt(b * b - 4 * a * c) - b) // (2 * a) + 1
    if start >= n:
        return 0

    # At offset i the charge is (trays + i) * (delay + slope*i + a*i*i).
    trays = charge[1][1] + start
    delay = (a * start + b) * start + c
    slope = 2 * a * start + b
    count = n - start
    linear = count * (count - 1) // 2
    square = linear * (2 * count - 1) // 3
    return (count * trays * delay + (delay + trays * slope) * linear
            + (slope + trays * a) * square + a * linear * linear)


def solve_rounded(data):
    """Sum freight and spacer costs from the zones where crate counts rise."""
    n, growth, offset, slots, c = data
    if not n:
        return 0
    first, phase = divmod(offset, slots)
    extra = (growth * (n - 1) + phase) // slots
    common = gcd(growth, slots)
    rise, period = growth // common, slots // common

    # Start with the last zone's crate count everywhere. For each extra
    # crate, remove the prefix before it is needed. Advancing one period
    # adds exactly 'rise' crates, so the cuts form at most nine sequences.
    lengths = squares = 0
    for j in range(min(extra, rise)):
        cut = ((j + 1) * slots - phase + growth - 1) // growth
        count = (extra - 1 - j) // rise + 1
        # Sum cut + period*i and its square for i from 0 to count - 1.
        shifts = period * (count * (count - 1) // 2)
        lengths += count * cut + shifts
        squares += count * cut * cut + 2 * cut * shifts
        squares += period * shifts * (2 * count - 1) // 3

    zones = n * (n - 1) // 2
    crates = (first + extra) * n - lengths
    weighted = (first + extra) * zones - (squares - lengths) // 2
    # Spacers and crate fees leave only the constant, x, y and x*y terms.
    return c[0] * n + c[1] * zones + c[2] * crates + c[4] * weighted
