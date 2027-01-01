"""Overflow parking and baggage transfer totals for the ferry terminal."""

from math import gcd, isqrt


def _positive(height, drop, start, stop):
    # Both peak heights are positive. The last strictly positive minute
    # on either side of the peak is at this integer distance.
    radius = isqrt((height - 1) // drop)
    if start <= -radius and stop > radius:
        width = 2 * radius + 1
        return width * height - drop * radius * (radius + 1) * width // 3
    lo = max(start, -radius)
    hi = min(stop, radius + 1)
    if hi <= lo:
        return 0
    # The difference of these square sums also works across negative offsets.
    squares = hi * (hi - 1) * (2 * hi - 1) - lo * (lo - 1) * (2 * lo - 1)
    return (hi - lo) * height - drop * (squares // 6)


def solve_curve(data):
    """Count waiting car-minutes above zero, less those above the lot limit."""
    n, test = data
    if not n:
        return 0
    # The outer quadratic is excess - drop*(x-peak)^2 with an integer peak.
    drop = -test[2]
    peak = test[3] // (2 * drop)
    excess = test[4] + drop * peak * peak
    spaces = test[6][5]
    return (_positive(excess, drop, -peak, n - peak)
            - _positive(excess - spaces, drop, -peak, n - peak))


def solve_rounded(data):
    """Sum bags left after full carts depart, using at most 20 partial steps."""
    n, rate, first, capacity, _ = data
    if not n:
        return 0
    # The cost is (first + rate*x) % capacity. Each period visits every
    # residue congruent to first modulo step exactly once.
    step = gcd(rate, capacity)
    period = capacity // step
    cycles = (n + period // 2) // period
    tail = n - cycles * period
    total = cycles * period * (2 * (first % step) + capacity - step) // 2
    # Use the nearer period boundary. Negative indices name the last
    # minutes of the previous period. Capacity never exceeds 40 bags.
    if tail < 0:
        for x in range(tail, 0):
            total -= (first + rate * x) % capacity
    else:
        for x in range(tail):
            total += (first + rate * x) % capacity
    return total
