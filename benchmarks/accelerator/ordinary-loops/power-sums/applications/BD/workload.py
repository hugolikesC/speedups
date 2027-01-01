"""Compute a corrected position moment for a synthetic line scanner.

A calibration strip contributes one sample per pixel. The optical axis is
pixel zero. The unnormalised fifth raw moment gives opposite contributions
from pixels at equal distances on either side of the axis. A quadratic
correction models a curvature bias that contributes equally at both pixels.
The calibration coefficient is in cubic pixels, so both terms and the
total are in pixels to the fifth power.
"""

from random import Random


def generate(seed, n):
    """Choose a short offset from the optical axis and a signed calibration."""
    rng = Random(seed)
    start = rng.randint(-96, 96)
    correction = rng.choice((-1, 1)) * rng.randint(1, 16)
    return start, start + n, correction


def total(start, stop, correction):
    return sum(x**2 * (x**3 + correction) for x in range(start, stop))


def check(start, stop, correction):
    """Subtract the power sums at the two exclusive bounds."""
    def prefix(t):
        # The differences from t to t+1 are t**5 and t**2 respectively.
        # These polynomial identities hold for negative coordinates too.
        p = t * (t - 1)
        fifth = p * p * (2 * p - 1) // 12
        second = p * (2 * t - 1) // 6
        return fifth + correction * second

    return prefix(stop) - prefix(start)
