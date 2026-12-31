"""Overtime cents for unloading a second wave on a shared warehouse floor."""

from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    area = 2 * draw(70, 130)
    slots = area // 2
    opening = draw(30, 60)
    growth = draw(1, 2)
    overflow_limit = draw(14, 34)
    minutes = draw(3, 6)
    callout = 100 * draw(18, 36)
    old_rate = draw(48, 74)
    new_rate = old_rate + draw(3, 9)
    change = draw(4, 7) * n // 10

    # Signed excess over the first wave's capacity before the intake cap.
    gap = opening - slots
    forecast = ("+", gap, ("*", growth, ("*", "x", ("+", "x", 1))))
    pallets = ("if", "<", growth, growth, gap - overflow_limit,
               forecast, overflow_limit)
    rate = ("if", "<", 0, 1, -change, old_rate, new_rate)
    labor = ("*", pallets, ("*", minutes, rate))
    return n, ("if", ">", growth, growth, gap, ("+", callout, labor), 0)


def direct(n, expr):
    _, _, growth, _, excess, charge, _ = expr
    _, callout, labor = charge
    _, pallets, unit = labor
    _, minutes, rate = unit
    limit = pallets[6]
    change = -rate[4]
    old, new = minutes * rate[5], minutes * rate[6]

    # The increase between two successive days grows by 2*growth.
    step = increment = 2 * growth
    total = 0
    for day in range(n):
        if excess > 0:
            total += callout + excess * (old if day < change else new)
        if excess < limit:
            excess += step
            step += increment
            if excess > limit:
                excess = limit
    return total
