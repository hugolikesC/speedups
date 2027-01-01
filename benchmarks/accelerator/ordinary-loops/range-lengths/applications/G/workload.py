"""Sum squared deviations of sampled station numbers from a survey target.

Stations are equally spaced along a synthetic survey line. Station zero
marks the datum and a negative target lies before it. The score covers
every sampled station in a distant section, in squared station intervals.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = 10**10 + rng.randint(0, 9)
    step = rng.randint(1, 3)
    target = rng.randint(-9, 9)
    span = n * step
    return base, span, step, target


def total(base, span, step, target):
    return sum((station - target) ** 2 for station in range(base, span + base, step))


def check(base, span, step, target):
    # Expand (first + k * step) squared for k from zero through count - 1.
    # The sum of twice k is count * (count - 1).
    count = (span + step - 1) // step
    first = base - target
    twice_sum = count * (count - 1)
    sum_squares = twice_sum * (2 * count - 1) // 6
    return count * first * first + first * step * twice_sum + step * step * sum_squares
