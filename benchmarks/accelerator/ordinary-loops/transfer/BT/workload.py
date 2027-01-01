"""Budget payments for a lab trial that heats or cools through freezing.

Programmed temperatures and interval widths use millionths of a degree
Celsius. Payments use millionths of a dollar. The interval starting at
zero pays the base fee per reading. Each successive interval pays one
increment more, so a reading just below zero earns one increment less.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cold = -rng.randint(12_000, 22_000) * 1_000
    warm = rng.randint(14_000, 26_000) * 1_000
    interval = rng.choice((500_000, 750_000, 1_000_000, 1_250_000, 2_000_000))
    base = rng.randint(180, 240)
    increment = rng.randint(1, 3)

    # Round the step toward zero so the ramp stays between its set points.
    step = (warm - cold) // max(1, n - 1)
    if rng.randrange(2):
        return n, warm, -step, interval, base, increment
    return n, cold, step, interval, base, increment


def total(n, start, step, interval, base, increment):
    payment = 0
    for i in range(n):
        payment += base + increment * ((step * i + start) // interval)
    return payment


def check(n, start, step, interval, base, increment):
    if n == 0:
        return 0
    end = start + (n - 1) * step
    low = min(start, end)
    high = max(start, end)
    spacing = abs(step)

    # Count every reading at the lowest rate, then add an increment
    # for each reading on or above each higher boundary.
    first_band = low // interval
    payment = n * (base + first_band * increment)
    for boundary in range((first_band + 1) * interval, high + 1, interval):
        readings = 1 + (high - boundary) // spacing
        payment += readings * increment
    return payment
