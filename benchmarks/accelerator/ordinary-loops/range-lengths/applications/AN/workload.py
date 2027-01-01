"""Sum signed pressure sensor errors in pascals over a backward review.

The offset is the error at calibration time, and drift is its change
in pascals per second. Starting within ten seconds of calibration, the
review takes one reading every two seconds toward earlier times. Samples
before calibration have negative time coordinates. An empty sum is zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.randint(0, 10)
    span = 2 * n
    step = -2
    drift = rng.choice((-4, -3, -2, -1, 1, 2, 3, 4))
    offset = rng.randint(-20, 20)
    return base, span, step, drift, offset


def total(base, span, step, drift, offset, /):
    error = 0
    for second in range(base, base - span, step):
        error += drift * second + offset
    return error


def check(base, span, step, drift, offset, /):
    # The first error is repeated once per sample. Sample j adds j drift
    # increments, so the number of increments is the sum from 0 to count - 1.
    count = span // abs(step)
    initial = drift * base + offset
    increments = count * (count - 1) // 2
    return count * initial + increments * drift * step
