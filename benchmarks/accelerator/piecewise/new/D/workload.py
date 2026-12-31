"""Postage for a two-bag mailing campaign sharing scheduled collections."""

from random import Random


def _contract(seed):
    rng = Random(seed)
    size = rng.randint(20, 50)
    capacity = 2 * size + rng.randint(12, 45)
    peak = capacity - rng.randint(2, size - 3)
    standard = rng.randint(25, 60)
    early = rng.randint(6, 17)
    late = early + rng.randint(2, 7)
    return size, capacity, peak, standard, early, late


def generate(seed, n):
    size, capacity, peak, standard, early, late = _contract(seed)
    span = max(1, n - 1)
    # Competing mail reserves 4*peak*x*(span-x)/span**2 slots.
    # For integral x*(span-x), rounding down its upper limit is exact.
    both = (capacity - 2 * size) * span * span // (4 * peak)
    one = (capacity - size) * span * span // (4 * peak)
    diverted = ("if", ">=", 1, -span, both, 0,
                ("if", "<", 1, -span, one, 2, 1))
    premium = ("if", "<", 0, 1, -((n + 1) // 2), early, late)
    expr = ("+", ("*", 2 * size, standard), ("*", ("*", size, diverted), premium))
    return n, expr


def direct(n, expr):
    _, (_, letters, standard), (_, (_, size, diverted), premium) = expr
    span = -diverted[3]
    both = diverted[4]
    one = diverted[6][4]
    change = -premium[4]
    early, late = size * premium[5], size * premium[6]
    base = letters * standard
    total = 0
    for x in range(n):
        demand = x * (span - x)
        if demand <= both:
            total += base
        else:
            extra = early if x < change else late
            total += base + (extra if demand <= one else 2 * extra)
    return total
