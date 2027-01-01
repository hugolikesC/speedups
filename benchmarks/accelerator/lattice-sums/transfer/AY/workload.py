"""Estimate extra sorting labor when two tray forecasts disagree.

Order x contains start + x stacked items. The second forecast includes
a small initial adjustment for packing losses and a slightly different
growth rate. Both planners round the predicted quantity up to whole
trays. Adding the denominator minus one before integer floor division
implements that ceiling, including exact fills.

A count mismatch triggers a manual re-sort of the last planned tray.
Before picking the next item, a worker checks each remaining item in
place, lifting and replacing the items above it. A pass over k items
costs k checks and k*(k-1) individual lifts or replacements. Ordinary
packing already covers the pick. The score sums the extra work over
independent orders in tenths of a second, using synthetic labor rates.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.randint(10, 18)
    start = rng.randint(5, 11)
    adjustment = rng.randint(2, 4)
    sign = rng.choice((-1, 1))
    scale = 10**7
    # The adjustment fades and eventually changes sign. Every rate
    # numerator is coprime to scale, so its reduced period is at least
    # ten million orders. At x = 1..999 the drift is below 0.04 item.
    # In each full cycle the positive bias spills the last 'adjustment'
    # fills. A negative bias removes a tray at fills 1..adjustment-1.
    drift = rng.choice((263, 281, 311, 347, 389))
    divisor = capacity * scale
    left = (1, start + capacity - 1, capacity)
    right = (scale - sign * drift,
             (start + sign * adjustment) * scale + divisor - 1, divisor)

    # Summing passes k = 1..t gives (t³-t)/3 moves and t*(t+1)/2
    # checks. Each move costs 3*u ticks and each check costs 2*v.
    u = rng.randint(1, 3)
    v = rng.randint(1, 4)
    # With y nominal trays, the last holds t = origin + x - capacity*y.
    # Expand first in x - capacity*y, keeping a full tray at exact fills.
    origin = start + capacity
    constant = origin * (origin + 1) * (u * (origin - 1) + v)
    linear = u * (3 * origin**2 - 1) + v * (2 * origin + 1)
    square = 3 * u * origin + v
    yes = (constant, linear, -capacity * linear,
           square, -2 * capacity * square, capacity**2 * square,
           u, -3 * capacity * u, 3 * capacity**2 * u, -capacity**3 * u)
    return n, left, "!=", right, yes, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Compare forecasts per order and charge for the occupied stack."""
    _, bias, capacity = left
    rate, offset, divisor = right
    u = yes[6]
    v = yes[3] - 3 * u * (bias + 1)
    labor = 0
    for x in range(n):
        trays = (x + bias) // capacity
        if trays != (rate * x + offset) // divisor:
            items = x + bias + 1 - capacity * trays
            labor += items * (items + 1) * (u * (items - 1) + v)
    return labor
