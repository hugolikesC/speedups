"""Spotlight intersections of two moving patterns on a virtual stage.

Sample two stripe centers every millisecond. Column j is the millimetre
interval [j, j+1) relative to stage center, so a negative coordinate
rounds down too. One track uses 22 binary fraction bits and the other
uses seven decimal places. Their fixed-point velocities are in their own
ticks per millisecond. Positions on this synthetic canvas are unbounded.

A spotlight follows the first stripe. A shared column triggers a brighter
pulse for that sample. To measure how far the light spreads from a chosen
cue column, sum brightness times squared column distance. This is the
second moment of exposure about the cue, in brightness units times square
millimetres times milliseconds. The second stripe only controls the pulse.
"""

from random import Random


def _moment(brightness, cue):
    """Expand brightness * (y - cue)**2 in the requested coefficient order."""
    return (brightness * cue * cue, 0, -2 * brightness * cue, 0, 0,
            brightness, 0, 0, 0, 0)


def generate(seed, n):
    rng = Random(seed)
    binary = 1 << 22
    decimal = 10_000_000
    direction = rng.choice((-1, 1))
    # Common starting point and nominal step, both in 64ths of a mm.
    start = -direction * rng.randint(300 * 64, 2100 * 64)
    step = direction * rng.choice((1, 3, 5, 7))

    # The initial signed separation is 0.250 to 0.425 mm. Opposite
    # velocity trims close it by 0.0000020 to 0.0000043 mm per sample,
    # so the centers cross at positive time and then trade sides.
    side = rng.choice((-1, 1))
    gap = rng.randint(250, 425) * (decimal // 1000)
    trim_a = rng.choice((3, 5, 7, 9))
    trim_b = rng.choice((13, 17, 19, 21))
    left = (step * (binary // 64) - side * trim_a,
            start * (binary // 64), binary)
    right = (step * (decimal // 64) + side * trim_b,
             start * (decimal // 64) - side * gap, decimal)

    # The odd binary slope alone gives a period of 2**22. In any block
    # of 64 early samples the first phase visits a rotated 1/64 grid
    # within 63*9/2**22 mm. Through sample 999 the gap is between 0.245
    # and 0.425 mm. Phases in (0.45, 0.55) always share a column.
    # Phases in (0.05, 0.20), or (0.80, 0.95) for the opposite side,
    # always split. Each block therefore has several of each and a switch.
    cue = rng.randint(-200, 200)
    normal = rng.randint(1, 3)
    pulse = normal + rng.randint(2, 6)
    return n, left, "==", right, _moment(pulse, cue), _moment(normal, cue)


def direct(n, left, rel, right, yes, no):
    """Advance both stripe centers by one time step and score the lit column."""
    velocity, position, scale = left
    other_velocity, other_position, other_scale = right
    pulse, normal = yes[5], no[5]
    cue = -no[2] // (2 * normal)
    exposure = 0
    for _ in range(n):
        column = position // scale
        brightness = pulse if column == other_position // other_scale else normal
        distance = column - cue
        exposure += brightness * distance * distance
        position += velocity
        other_position += other_velocity
    return exposure
