"""Count possible five-trigger traces across a two-channel timer test.

Both gate lengths are measured in ticks. The test sweeps each length
downward independently. Two named triggers belong to each channel and a
fifth can use either one. Triggers on the same channel need distinct ticks.
The count includes the gate settings, the fifth trigger's channel and the
tick assigned to every trigger. An empty sweep contributes no traces.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = (isqrt(4 * n) + 1) // 2
    height = (n + width // 2) // width if width else 0
    x_start = rng.randint(100_000_000, 250_000_000)
    y_start = rng.randint(100_000_000, 250_000_000)
    x_step = -rng.randint(2, 9)
    y_step = -rng.randint(10, 17)
    x_stop = x_start + width * x_step
    y_stop = y_start + height * y_step
    return x_start, x_stop, x_step, y_start, y_stop, y_step


def total(x_start, x_stop, x_step, y_start, y_stop, y_step):
    traces = 0
    for x in range(x_start, x_stop, x_step):
        for y in range(y_start, y_stop, y_step):
            x_pairs = x * (x - 1)
            y_pairs = y * (y - 1)
            traces += x_pairs * y_pairs * (x + y - 4)
    return traces


def check(x_start, x_stop, x_step, y_start, y_stop, y_step):
    # Choose unordered sets of ticks on each axis independently.
    def choices(lengths):
        pairs = triples = 0
        for k in lengths:
            pairs += (k**2 - k) // 2
            triples += (k**3 - 3 * k**2 + 2 * k) // 6
        return pairs, triples

    x2, x3 = choices(range(x_start, x_stop, x_step))
    y2, y3 = choices(range(y_start, y_stop, y_step))
    # Either channel takes the extra trigger. Each pair and triple of
    # tick sets admits 2! times 3! assignments of the named triggers.
    return 12 * (x3 * y2 + x2 * y3)
