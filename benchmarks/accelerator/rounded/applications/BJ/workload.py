"""Water used in millilitres by a garden sprinkler on a rising timer schedule.

Each run includes a fixed number of complete sweeps. The controller then
allows extra sweeps only if they fit in that run's additional time budget.
Unused milliseconds expire so the sprinkler never stops partway across a bed.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    sweep_seconds = rng.randint(12, 45)
    d = 1000 * sweep_seconds
    a = rng.randint(2, 19)  # Milliseconds added to the allowance per run
    b = rng.randrange(d)    # Initial allowance is less than a full sweep
    flow = rng.randrange(60, 181, 10)  # Millilitres per second
    per_sweep = flow * sweep_seconds
    baseline = rng.randint(2, 9) * per_sweep
    c = (baseline, 0, per_sweep, 0, 0, 0, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    per_sweep = c[2]
    standard_sweeps = c[0] // per_sweep
    allowance = b
    water = 0
    for _ in range(n):
        extra = allowance // d
        water += (standard_sweeps + extra) * per_sweep
        allowance += a
    return water
