"""Exact pad area and trolley travel for the tray packing line."""

from math import gcd, isqrt


def solve_curve(data):
    n, (_, (_, area, _), layers) = data
    grams, constant = layers[2], layers[4]
    # Row count r starts at one. A single pad suffices strictly below
    # the load limit, so r*(r+1) may reach at most (limit-1)//grams.
    limit = 2 * grams - constant
    cells = (limit - 1) // grams
    single = min(n, (isqrt(4 * cells + 1) - 1) // 2)
    # The first k trays have k*(k+1)*(k+2)//3 cells in all.
    twice = 2 * n * (n + 1) * (n + 2)
    return area * (twice - single * (single + 1) * (single + 2)) // 3


def solve_rounded(data):
    n, a, b, d, costs = data
    if not n:
        return 0

    # The round trip to bay x covers costs[2] + costs[4]*x metres.
    # Visiting the first k bays once costs k*(linear + spacing*k).
    spacing = costs[4] // 2
    linear = costs[2] - spacing
    last = (a * (n - 1) + b) // d
    total = last * n * (linear + spacing * n)
    first, residue = divmod(b, d)
    rises = last - first
    if not rises:
        return total

    # Each extra load j starts at bay ceil((j*d-residue)/a).
    # Subtract the cost of all earlier bays for that load. Increasing
    # j by one period shifts the start by jump bays. The period is at most 7.
    g = gcd(a, d)
    period, jump = a // g, d // g
    blocks, tail = divmod(rises, period)
    shift = blocks * jump
    # Sum the shifts and squared shifts across the complete blocks.
    s1 = shift * (blocks - 1) // 2
    s2 = s1 * jump * (2 * blocks - 1) // 3
    c0 = linear * s1 + spacing * s2
    c1 = linear * blocks + 2 * spacing * s1
    c2 = spacing * blocks
    for j in range(1, min(period, rises) + 1):
        start = (j * d - residue + a - 1) // a
        total -= c0 + start * (c1 + start * c2)
        if j <= tail:
            start += shift
            total -= start * (linear + spacing * start)
    return total
