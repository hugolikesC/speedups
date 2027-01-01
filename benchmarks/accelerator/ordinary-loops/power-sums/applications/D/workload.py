"""Sum squared timing errors for a synthetic event recorder.

Time zero is the trigger. The expected pulse can lead or lag the trigger
by a small calibration offset. Each integer nanosecond from start up to
but excluding stop is one possible pulse timestamp. The result is the
sum in squared nanoseconds, so early and late errors both contribute.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = -rng.randint(100_000_000, 30_000_000_000)
    reference = rng.randint(-250, 250)
    return start, start + n, reference


def total(start, stop, reference):
    return sum((tick - reference) ** 2 for tick in range(start, stop))


def check(start, stop, reference):
    # F(x) = x(x - 1)(2x - 1)/6 satisfies F(x + 1) - F(x) = x**2
    # for every integer x, including negative offsets and zero.
    lo = start - reference
    hi = stop - reference
    upper = hi * (hi - 1) * (2 * hi - 1)
    lower = lo * (lo - 1) * (2 * lo - 1)
    return (upper - lower) // 6
