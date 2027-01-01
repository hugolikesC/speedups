"""Locker visit wages and return cage handling distances."""

from math import gcd


def solve_curve(data):
    n, visit = data
    # Every visit lasts the same number of minutes. The split branch adds
    # the overtime premium for each minute beyond the regular allowance.
    minutes, price, late = visit[3], visit[5], visit[6]
    remaining = -late[4]
    premium = late[6][2][1]
    return n * price + max(0, n * minutes - remaining) * premium


def solve_rounded(data):
    n, growth, offset, capacity, c = data
    # The generator charges c[2]*y + c[5]*y**2 for y cages in one wave.
    base, residue = divmod(offset, capacity)
    if residue + growth * (n - 1) < capacity:
        return n * base * (c[2] + base * c[5])

    # After one period every wave needs exactly rise additional cages.
    common = gcd(growth, capacity)
    period, rise = capacity // common, growth // common
    cycles, tail = divmod(n, period)

    # Sum y and y**2 on a single period and on its initial tail waves.
    # Each extra cage changes the square by 2*y - 1 at the new level y.
    full_y, full_sq = period * base, period * base * base
    tail_y, tail_sq = tail * base, tail * base * base
    for level in range(1, rise + 1):  # Growth is at most nine parcels.
        start = (capacity * level - residue + growth - 1) // growth
        delta = 2 * (base + level) - 1
        full_y += period - start
        full_sq += (period - start) * delta
        if start < tail:
            tail_y += tail - start
            tail_sq += (tail - start) * delta

    # Cycle k adds k*rise to each y. Expand the shifted squares and use
    # the first two power sums. The final partial cycle starts at shift.
    shift = cycles * rise
    sum_shift = shift * (cycles - 1) // 2
    sum_sq_shift = sum_shift * rise * (2 * cycles - 1) // 3
    cages = cycles * full_y + period * sum_shift + tail_y + tail * shift
    squares = cycles * full_sq + 2 * full_y * sum_shift + period * sum_sq_shift
    squares += tail_sq + shift * (2 * tail_y + tail * shift)
    return c[2] * cages + c[5] * squares
