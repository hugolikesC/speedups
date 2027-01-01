"""Estimate the mean net earnings of a carton packing line during a shift.

Production ramps up as orders taper off. A conveyor limits dispatch and
other lines take any overflow. Sample both ends of the shift and n-2
equally spaced times between them. Divide the total by n*(n-1) to obtain
mean cents per minute. Scaling by n-1 keeps fractional rates exact.
"""

from random import Random


def _scale(span):
    # Encode the time denominator in at most three base-million digits.
    base = 1000000
    upper, low = divmod(span, base)
    if not upper:
        return low
    high, middle = divmod(upper, base)
    if high:
        upper = ("+", ("*", high, base), middle)
    return ("+", ("*", upper, base), low)


def generate(seed, n):
    rng = Random(seed)
    span = n - 1
    scale = _scale(span)
    capacity = rng.randint(50, 90)  # cartons per minute
    shortfall = rng.randint(12, 24)
    slack = rng.randint(12, 24)
    rise = rng.randint(3 * shortfall, 4 * shortfall)
    fall = rng.randint(3 * slack, 4 * slack)
    initial_supply = capacity - shortfall
    initial_orders = capacity + fall - slack

    supply = ("+", ("*", initial_supply, scale), ("*", rise, "x"))
    orders = ("-", ("*", initial_orders, scale), ("*", fall, "x"))
    gap = (initial_supply - initial_orders) * span
    slower = ("if", "<=", 0, rise + fall, gap, supply, orders)

    # The first and last samples that fill the conveyor are inclusive.
    first = (shortfall * span + rise - 1) // rise
    last = span - (slack * span + fall - 1) // fall
    packed = ("if", "<=", 1, -first - last, first * last,
              ("*", capacity, scale), slower)

    margin = rng.randint(2, 7)  # cents per carton after variable costs
    # Fixed line costs are covered at capacity but exceed both end rates.
    overhead = margin * capacity - rng.randint(1, margin * min(shortfall, slack) - 1)
    return n, ("-", ("*", margin, packed), ("*", overhead, scale))


def direct(n, expr):
    _, income, costs = expr
    _, margin, packed = income
    conveyor, slower = packed[-2:]
    supply, orders = slower[-2:]
    span = n - 1
    limit = conveyor[1] * span
    available = supply[1][1] * span
    requested = orders[1][1] * span
    rise, fall = supply[2][1], orders[2][1]
    fixed = costs[1] * span
    total = 0
    for _ in range(n):
        total += margin * min(available, requested, limit) - fixed
        available += rise
        requested -= fall
    return total
