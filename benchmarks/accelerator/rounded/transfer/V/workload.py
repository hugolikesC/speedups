"""Score a voltage monitor during a descending calibration sweep.

The reference drops by whole microvolts per sample. The measured ramp
starts with a positive offset and falls slightly faster. The monitor
reports the lower whole microvolt, even below zero. Sum squared errors
in microvolts squared to penalize both overshoot and undershoot.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    d = rng.choice((44_100, 48_000, 96_000))  # samples per second
    start = rng.randint(200, 900)
    step = rng.randint(1, 4)
    offset = rng.randint(3, 18)
    drift = rng.randint(1, 225)  # extra microvolts lost per second

    # At sample x, elapsed time is x/d seconds. Keep a common denominator.
    a = -(step * d + drift)
    b = (start + offset) * d
    # Expand (reading - start + step*x) squared.
    c = (start * start, -2 * start * step, -2 * start,
         step * step, 2 * step, 1, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    reference = -c[2] // 2
    step = c[4] // 2
    signal = b
    total = 0
    for _ in range(n):
        reading = signal // d
        error = reading - reference
        total += error * error
        signal += a
        reference -= step
    return total
