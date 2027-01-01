"""Score temperature drift during a fixed calibration run.

A probe in a constant-temperature bath starts with a signed error in
microdegrees Celsius. Its error changes by a fixed number of microdegrees
per second. We sample at the start of each second and sum the squared
errors in square microdegrees Celsius. Errors on opposite sides of the
target both contribute to the penalty.

An empty run has no penalty. A single sample uses the initial error.
In the four-second example the errors are -3, -1, 1 and 3.

>>> total(0, 7, -2)
0
>>> total(1, 7, -2)
49
>>> total(4, -3, 2)
20
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    initial_error = rng.randint(-1000, 1000)
    drift_per_second = rng.randint(-3, 3)
    return n, initial_error, drift_per_second


def total(seconds, initial_error, drift_per_second):
    return sum(
        (initial_error + second * drift_per_second) ** 2
        for second in range(seconds)
    )


def check(seconds, initial_error, drift_per_second):
    """Advance the squared error using its constant second difference."""
    penalty = 0
    square = initial_error * initial_error
    change = drift_per_second * (2 * initial_error + drift_per_second)
    second_difference = 2 * drift_per_second * drift_per_second
    for _ in range(seconds):
        penalty += square
        square += change
        change += second_difference
    return penalty
