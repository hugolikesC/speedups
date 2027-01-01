"""Measure trigger error across a simulated two-channel delay sweep.

Both channels receive the same pulse. Each has its own target delay in
picoseconds from a common reference edge. At each setting the number of
readings on each channel weights its squared error. The total is the sum
of squared errors in square picoseconds over all readings and settings.
The late sweep starts ten milliseconds later but keeps the same targets.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    start = rng.randint(0, 4)
    stride = rng.randint(1, 3)
    if distant:
        start += 10**10
    stop = start + stride * n
    target_a, target_b = rng.sample(range(1, 6), 2)
    reads_a, reads_b = rng.sample(range(1, 6), 2)
    return start, stop, stride, target_a, target_b, reads_a, reads_b


def total(start, stop, stride, target_a, target_b, reads_a, reads_b):
    return sum(
        reads_a * (delay - target_a)**2 + reads_b * (delay - target_b)**2
        for delay in range(start, stop, stride)
    )


def check(start, stop, stride, target_a, target_b, reads_a, reads_b):
    n = (stop - start) // stride
    if n == 0:
        return 0
    # Mean squared error equals variance plus squared bias. Both channels
    # see the same progression, with variance stride**2 * (n**2 - 1) / 12.
    # Keep twice the mean and twelve times the variance to avoid fractions.
    twice_mean = start + stop - stride
    spread = stride**2 * (n**2 - 1)
    bias_a = twice_mean - 2 * target_a
    bias_b = twice_mean - 2 * target_b
    bias_sum = reads_a * bias_a**2 + reads_b * bias_b**2
    return n * ((reads_a + reads_b) * spread + 3 * bias_sum) // 12
