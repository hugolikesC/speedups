"""Predict the accumulated reading from a light sensor calibration sweep.

The driver holds each input code for one sample, starting at code zero.
The sensor reports integer counts using a cubic response curve. Every
sample includes seven counts of dark signal, even with the lamp off.
The total can be compared with the instrument's count for a complete sweep.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    gain = rng.randint(125, 500)
    quadratic = rng.randint(-8, 8)
    cubic = rng.randint(1, 4)
    return n, gain, quadratic, cubic


def total(n, gain, quadratic, cubic):
    return sum(
        7 + gain * code + quadratic * code**2 + cubic * code**3
        for code in range(n)
    )


def check(n, gain, quadratic, cubic):
    # Over consecutive codes, the sum of cubes is the square of the sum.
    code_sum = n * (n - 1) // 2
    square_sum = n * (n - 1) * (2 * n - 1) // 6
    return 7 * n + gain * code_sum + quadratic * square_sum + cubic * code_sum**2
