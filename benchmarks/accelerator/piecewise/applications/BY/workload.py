"""Payroll for a packing run with a team award and a stretch bonus."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    opening = rng.randint(4, 11)
    final_load = rng.randint(5, 13)
    daily = rng.randrange(11000, 17501, 100)
    award = rng.randrange(2500, 9001, 100)
    extra = rng.randrange(400, 1201, 50)
    target_percent = rng.randint(70, 82)
    stretch_percent = rng.randint(91, 97)

    # One more packer and one fewer carton per packer on each shift.
    first_load = final_load + max(0, n - 1)
    trend = first_load - opening
    best = max(0, min(n - 1, trend // 2))
    peak = (opening + best) * (first_load - best)
    target = peak * target_percent // 100
    stretch = (peak * stretch_percent + 99) // 100

    crew = ("+", opening, "x")
    initial = opening * first_load
    ordinary = ("if", ">", -1, trend, initial - target, award, 0)
    premium = ("+", award, ("*", crew, extra))
    bonus = ("if", ">=", -1, trend, initial - stretch, premium, ordinary)
    return n, ("+", ("*", crew, daily), bonus)


def direct(n, expr):
    _, wages, bonus = expr
    _, crew, daily = wages
    _, _, _, trend, cutoff, premium, ordinary = bonus
    opening = crew[1]
    first_load = opening + trend
    initial = opening * first_load
    stretch = initial - cutoff
    target = initial - ordinary[4]
    award = ordinary[5]
    high_rate = daily + premium[2][2]

    total = 0
    for x in range(n):
        workers = opening + x
        cartons = workers * (first_load - x)
        if cartons >= stretch:
            total += workers * high_rate + award
        elif cartons > target:
            total += workers * daily + award
        else:
            total += workers * daily
    return total
