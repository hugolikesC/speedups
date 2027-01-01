"""Sum relative gain corrections for selected samples in a recorder log.

A recorder marks its trigger as tick zero. A review starts at an earlier
sample and steps backward through the log, keeping one sample per stride.
The calibration represents a dimensionless fractional gain correction in
fixed-point units of 2^-60. Drift is the signed change in those units per
forward tick. The sum in the same units supplies the numerator for a mean
over the selected samples. An empty selection contributes zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = -rng.randint(100_000_000, 10_000_000_000_000)
    stride = -rng.randint(2, 32)
    stop = start + n * stride
    trigger_correction = rng.randint(-500, 500)
    drift = rng.choice((-3, -2, -1, 1, 2, 3))
    return start, stop, stride, trigger_correction, drift


def total(start, stop, stride, trigger_correction, drift):
    return sum(trigger_correction + drift * tick for tick in range(start, stop, stride))


def check(start, stop, stride, trigger_correction, drift):
    """Pair opposite ends of the progression, including a doubled middle term."""
    if start <= stop:
        return 0
    spacing = -stride
    count = 1 + (start - stop - 1) // spacing
    last = start - (count - 1) * spacing
    pair_sum = 2 * trigger_correction + drift * (start + last)
    return count * pair_sum // 2
