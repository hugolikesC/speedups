"""Exact sleeve and carton charges for weekly ceramic bowl deliveries."""

from math import gcd


def _extra(levels, remainder, growth, capacity):
    """Sum the dispatch counts for the highest consecutive carton levels."""
    # At t weeks before the end, the order reaches level i below the
    # maximum exactly when growth*t <= remainder + i*capacity.
    # Each level therefore occurs in one plus that quotient's floor.
    if growth == 1:
        return levels * (2 * (1 + remainder) + (levels - 1) * capacity) // 2

    # After reduction, growth is at most three and coprime to capacity.
    # Each complete cycle of residues sums to growth*(growth-1)/2.
    cycles, tail = divmod(levels, growth)
    residues = cycles * (growth * (growth - 1) // 2)
    if tail:
        residues += remainder % growth
        if tail == 2:
            residues += (remainder + capacity) % growth
    pairs = levels * (levels - 1) // 2
    return levels + (levels * remainder + pairs * capacity - residues) // growth


def solve(n, a, b, d, expr, total):
    """Use the small range of weekly growth rates to sum whole cartons."""
    if not n:
        return 0

    # Each bowl gets a sleeve. Recover actual units before reducing the
    # rounded line. Removing the fractional part of b/g preserves its floor.
    bowls = n * (b - d + 1) + a * (n * (n - 1) // 2)
    g = gcd(a, d)
    a, b, d = a // g, b // g, d // g
    first = b // d
    last, rem = divmod(a * (n - 1) + b, d)
    cartons = n * first + _extra(last - first, rem, a, d)

    # The first week needs at most two cartons. All discount thresholds
    # start at four or more, so the same level count works for every band.
    savings = 0
    while expr[0] == "-":
        _, expr, band = expr
        levels = last + band[5]
        if levels > 0:
            savings += band[6][1] * _extra(levels, rem, a, d)

    sleeve = expr[1][1]
    rate = expr[2][2]
    renewal, original, revised = -rate[5], rate[6], rate[7]
    base = sleeve * bowls - savings
    if n <= renewal:
        return base + original * cartons
    # Apply the old price only to cartons dispatched before renewal.
    top, rem = divmod(a * (renewal - 1) + b, d)
    early = renewal * first + _extra(top - first, rem, a, d)
    return base + revised * cartons - (revised - original) * early
