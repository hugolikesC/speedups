"""Compare temporary zero adjustments during a voltage monitor drift test.

The predicted error changes by a fixed number of nanovolts per sample.
The adjustment applies throughout a symmetric window, including its edges.
The centre and radius use half-sample ticks so the window can be centred
between readings. The score sums squared errors in square nanovolts.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    bias = rng.randint(-120, 120)
    drift = rng.choice((-4, -2, -1, 1, 2, 4))
    adjustment = rng.choice((-1, 1)) * rng.randint(5, 45)
    jitter = n // 5
    centre = max(1, n - 1 + rng.randint(-jitter, jitter))
    radius = rng.randint(max(1, n // 3), max(1, n // 2))
    return n, bias, drift, adjustment, centre, radius


def total(n, bias, drift, adjustment, centre, radius):
    score = 0
    for i in range(n):
        error = bias + drift * i
        if (2 * i - centre) ** 2 <= radius ** 2:
            score += (error - adjustment) ** 2
        else:
            score += error ** 2
    return score


def check(n, bias, drift, adjustment, centre, radius):
    # First score the whole ramp without adjustment.
    indices = n * (n - 1) // 2
    squares = n * (n - 1) * (2 * n - 1) // 6
    baseline = n * bias * bias + 2 * bias * drift * indices + drift * drift * squares

    # Sum the linear errors between the first and last included samples.
    first = max(0, (centre - radius + 1) // 2)
    last = min(n - 1, (centre + radius) // 2)
    count = max(0, last - first + 1)
    error_sum = count * bias + drift * ((first + last) * count // 2)
    return baseline + count * adjustment * adjustment - 2 * adjustment * error_sum
