"""Count cell visits in a synthetic sequence of growing rectangular blocks.

At position x a block has x layers, x + 1 rows per layer and x + 2
cells per row. Each cell costs one unit of work. Starting near ten
billion, the run samples every second or third position until the end
of the span, excluding the endpoint. An empty run costs zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = 10**10 + rng.randint(0, 9999)
    step = rng.choice((2, 3))
    span = n * step
    return base, span, step


def total(base, span, step, /):
    return sum(x * (x + 1) * (x + 2) for x in range(base, base + span, step))


def check(base, span, step, /):
    # With y = x + 1 the load is y**3 - y. Write 2*y = center + d,
    # where center is twice the mean of y across the progression.
    # Opposite deviations cancel in the sums of d and d**3.
    # The sum of d**2 is n * (n**2 - 1) * step**2 / 3.
    n = (span + step - 1) // step
    center = 2 * (base + 1) + (n - 1) * step
    return n * center * (center**2 + (n**2 - 1) * step**2 - 4) // 8
