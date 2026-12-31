"""Daily wear reserve for a seasonal amusement ride, in cents."""

from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    span = max(1, n - 1)
    scale = span * span

    # Forecast demand is 4*x*(span-x) in units of 1/scale.
    # The regular timetable starts at equality. The other two thresholds
    # must be exceeded, so their integer cutoffs round down.
    regular_at = (scale * draw(25, 40) + 99) // 100
    peak_above = scale * draw(78, 90) // 100
    loaded_above = scale * draw(53, 68) // 100
    credit_days = (n * draw(23, 46) + 99) // 100

    quiet = draw(30, 50)
    regular = quiet + draw(20, 35)
    peak = regular + draw(25, 45)
    base = draw(8, 16)
    loaded = base + draw(3, 8)
    credit = draw(2, 6)

    lower = ("if", ">=", -4, 4 * span, -regular_at, regular, quiet)
    cycles = ("if", ">", -4, 4 * span, -peak_above, peak, lower)
    unit_cost = ("if", "<", 4, -4 * span, loaded_above, loaded, base)
    allowance = ("if", "<", 0, 1, -credit_days, -credit, 0)
    return n, ("*", cycles, ("+", unit_cost, allowance))


def direct(n, expr):
    _, cycles, rates = expr
    _, unit_cost, allowance = rates
    span = cycles[3] // 4
    peak_above, peak, lower = -cycles[4], cycles[5], cycles[6]
    regular_at, regular, quiet = -lower[4], lower[5], lower[6]
    loaded_above, loaded, base = unit_cost[4:]
    credit_days, adjustment = -allowance[4], allowance[5]

    total = 0
    for day in range(n):
        demand = 4 * day * (span - day)
        if demand > peak_above:
            runs = peak
        elif demand >= regular_at:
            runs = regular
        else:
            runs = quiet
        rate = loaded if demand > loaded_above else base
        if day < credit_days:
            rate += adjustment
        total += runs * rate
    return total
