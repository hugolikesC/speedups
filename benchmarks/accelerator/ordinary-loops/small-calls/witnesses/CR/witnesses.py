"""Large square sums with no positional arguments.

A sensor starts exactly on target and drifts one unit per sample. The
first calculation totals squared error over all identical channels.
The second scores every possible integer offset in a calibration band.
Both ranges can be long even when every supplied argument is small.
"""


def drift(*, samples=1_000_000_000_001, channels=1):
    return sum(channels * i**2 for i in range(samples))


def calibration(*, first=-1_000_000, stop=1_000_001):
    score = 0
    for offset in range(first, stop):
        score += offset**2
    return score


def _prefix(k):
    # F(k+1) - F(k) = k**2 for every integer k. Subtracting endpoint
    # values therefore works even when an interval crosses zero.
    return (k - 1) * k * (2 * k - 1) // 6


def witnesses():
    per_channel = _prefix(1_000_000_000_001)
    upper = _prefix(1_000_001)
    lower = _prefix(-1_000_000)
    return [
        (drift, (), {}, per_channel),
        (drift, (), {"channels": 7}, 7 * per_channel),
        (drift, (), {"samples": 10**15, "channels": 2}, 2 * _prefix(10**15)),
        (calibration, (), {}, upper - lower),
        (calibration, (), {"first": 1}, upper),
        (calibration, (), {"stop": 0}, -lower),
        (calibration, (), {"stop": 8}, _prefix(8) - lower),
        (calibration, (), {"first": -9}, upper - _prefix(-9)),
    ]
