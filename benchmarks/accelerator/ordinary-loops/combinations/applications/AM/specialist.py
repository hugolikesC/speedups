"""Count stake readings using the repeating distance past the last stake."""

from math import gcd


def total(n, initial_length, extension, offset, spacing, seconds_per_stake):
    """Sum the reaches from the reference stake and remove partial spans.

    For g = gcd(extension, spacing), the remainders visit every value
    congruent to the first reach modulo g exactly once per period. In
    sorted order they start at reach % g and increase by g. Their sum
    follows from the two endpoints even when visits occur out of order.
    """
    reach = initial_length + offset
    if n < 2 or extension == 0:
        return n * (reach // spacing) * seconds_per_stake

    g = gcd(extension, spacing)
    period = spacing // g
    period_sum = period * (2 * (reach % g) + spacing - g) // 2
    cycles, tail = divmod(n, period)
    partial_metres = cycles * period_sum

    # Add the visited prefix or subtract the unvisited suffix, whichever is shorter.
    if tail <= period - tail:
        for i in range(tail):
            partial_metres += (reach + i * extension) % spacing
    else:
        partial_metres += period_sum
        for i in range(tail, period):
            partial_metres -= (reach + i * extension) % spacing

    metres = n * (2 * reach + (n - 1) * extension) // 2
    readings = (metres - partial_metres) // spacing
    return readings * seconds_per_stake
