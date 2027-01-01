"""Score a motion chart by the sum of squared distances from a target.

A carriage starts on either side of a mark on a rail. The chart records
its signed offset in micrometres at equal time intervals, starting at the
initial position. Each reading adds a penalty in square micrometres.
The carriage moves by the same signed distance between readings.

>>> total(0, 10, 2)
0
>>> total(1, 7, -3)
49
>>> total(4, -3, 2)
20
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    start_um = rng.choice((-1, 1)) * rng.randint(1, 400)
    step_um = rng.choice((-1, 1)) * rng.randint(1, 8)
    return n, start_um, step_um


def total(samples, start_um, step_um):
    penalty = 0
    offset = start_um
    for _ in range(samples):
        penalty += offset * offset
        offset += step_um
    return penalty


def check(samples, start_um, step_um):
    """Expand the squared offset at index i and sum its three terms."""
    index_sum = samples * (samples - 1) // 2
    square_sum = samples * (samples - 1) * (2 * samples - 1) // 6
    return (
        samples * start_um**2
        + 2 * start_um * step_um * index_sum
        + step_um**2 * square_sum
    )
