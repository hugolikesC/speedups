"""Accumulate cubed timestamp errors while reading a sampling log backwards.

Sample times are microseconds relative to a calibration pulse. Negative
times precede that pulse. The clock starts with a measured offset in
picoseconds at the pulse. Each part per million of signed drift adds one
picosecond of error per microsecond. The sum in picoseconds cubed is the
numerator of the third moment about zero, so large early and late errors
contribute with opposite signs.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    newest = rng.randint(10**8, 10**13)
    stride = -rng.randint(2, 90)
    stop = newest + n * stride
    drift_ppm = rng.choice((-1, 1)) * rng.randint(1, 25)
    offset_ps = rng.randint(-500, 500)
    return newest, stop, stride, drift_ppm, offset_ps


def total(newest, stop, stride, drift_ppm, offset_ps):
    result = 0
    for stamp in range(newest, stop, stride):
        error = offset_ps + stamp * drift_ppm
        result += error ** 3
    return result


def check(newest, stop, stride, drift_ppm, offset_ps):
    # The errors form an arithmetic progression. About its midpoint the
    # odd powers cancel and the mean square deviation is (n² - 1) step² / 12.
    # Expand the cube using twice the midpoint to keep all arithmetic integral.
    n = len(range(newest, stop, stride))
    step = stride * drift_ppm
    twice_mid = 2 * (offset_ps + newest * drift_ppm) + (n - 1) * step
    return n * twice_mid * (twice_mid ** 2 + (n ** 2 - 1) * step ** 2) // 8
