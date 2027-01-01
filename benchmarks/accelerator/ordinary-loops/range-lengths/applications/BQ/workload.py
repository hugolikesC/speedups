"""Find the first moment of a row of point masses in a simulation.

The model places a mass every three millimetres. Mass in micrograms
increases linearly with position measured from a fixed origin. The sum
of position times mass is the numerator of the centre of mass calculation,
in microgram millimetres. An empty row contributes zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    step = 3
    base = 10**10 + rng.randrange(step)
    span = n * step
    intercept = rng.randint(1, 9)
    slope = rng.randint(1, 5)
    return base, span, step, intercept, slope


def total(base, span, step, intercept, slope, /):
    moment = 0
    for x in range(base, base + span, step):
        moment += x * (intercept + slope * x)
    return moment


def check(base, span, step, intercept, slope, /):
    # Expand x and x squared using x = base + step * k for 0 <= k < n.
    n = span // step
    sum_k = n * (n - 1) // 2
    sum_k2 = n * (n - 1) * (2 * n - 1) // 6
    sum_x = n * base + step * sum_k
    sum_x2 = n * base**2 + 2 * base * step * sum_k + step**2 * sum_k2
    return intercept * sum_x + slope * sum_x2
