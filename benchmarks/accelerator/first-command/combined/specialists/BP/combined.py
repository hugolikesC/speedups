"""Totals for long-lens rentals and nightly archive checks."""

from math import isqrt


def solve_curve(data):
    n, (_, rent, peak) = data
    cap = -rent[4]
    discount = rent[5][2][1]
    # Above the capped daily price, the first days cost cap, cap-1, ...
    # extra discount units. Stop the progression when the rental ends.
    days = min(n, cap)
    cost = n * rent[6] + discount * days * (2 * cap - days + 1) // 2

    # The monic quadratic has two integral roots, both charged peak days.
    gap = isqrt(peak[3] ** 2 - 4 * peak[4])
    first = (-peak[3] - gap) // 2
    return cost + peak[5] * max(0, min(n - first, gap + 1))


def solve_rounded(data):
    n, a, b, d, costs = data
    # Only the constant, linear read cost and per-card charge are present.
    reads = n * costs[0] + costs[1] * n * (n - 1) // 2

    # The first shoot plus carry fits on one card, so a < d and d <= b < 2*d.
    mounts = n
    b -= d
    while (end := a * n + b) >= d:
        # Count nights per extra card from the last card backwards.
        # The new counts are floor((d*j + remainder)/a) for j below n.
        n, remainder = divmod(end, d)
        step, slope = divmod(d, a)
        base, b = divmod(remainder, a)
        mounts += n * base + step * n * (n - 1) // 2
        # Only the residual line remains. Zero slope ends the loop as b < d.
        a, d = slope, a
    return reads + costs[2] * mounts
