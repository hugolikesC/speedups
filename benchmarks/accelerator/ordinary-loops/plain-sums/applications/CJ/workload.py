"""Sum dispatch penalties over a rectangular grid of synthetic scenarios.

Each row gives the departure delay in clock ticks. Each column gives the
number of extra crates above a target load. A dispatch incurs a fixed
handling fee, a quadratic delay cost and a cubic excess load cost, all in
penalty points. The result is the total points across all sampled cells.
"""


from math import isqrt
from random import Random


def generate(seed, n, distant):
    """Round the grid up to complete rows and shift only the delay axis."""
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    first_tick = rng.randint(0, 4) + (10**10 if distant else 0)
    first_load = rng.randint(0, 4)
    tick_step = rng.randint(1, 3)
    load_step = rng.randint(1, 3)
    stop_tick = first_tick + rows * tick_step
    stop_load = first_load + columns * load_step
    delay_rate = rng.randint(1, 5)
    load_rate = rng.randint(1, 5)
    fee = rng.randint(1, 5)
    return (
        first_tick, stop_tick, tick_step, first_load, stop_load, load_step,
        delay_rate, load_rate, fee,
    )


def total(first_tick, stop_tick, tick_step, first_load, stop_load, load_step,
          delay_rate, load_rate, fee):
    points = 0
    for delay in range(first_tick, stop_tick, tick_step):
        for extra in range(first_load, stop_load, load_step):
            points += delay_rate * delay**2 + load_rate * extra**3 + fee
    return points


def check(first_tick, stop_tick, tick_step, first_load, stop_load, load_step,
          delay_rate, load_rate, fee):
    """Count each row cost once per column and each column cost once per row."""
    delays = range(first_tick, stop_tick, tick_step)
    loads = range(first_load, stop_load, load_step)
    rows, columns = len(delays), len(loads)
    delay_points = delay_rate * sum(d * d for d in delays)
    load_points = load_rate * sum(c * c * c for c in loads)
    return columns * delay_points + rows * load_points + rows * columns * fee
