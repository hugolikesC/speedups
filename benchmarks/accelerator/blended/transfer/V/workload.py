"""Score the visible luminance mismatch in a graphics wipe.

An overlay covers an 80-nit grey plate one equal-width strip per frame.
Its luminance ramps down through the plate level and holds at a chosen
shadow level. Some preview displays also limit highlight headroom.
The signed ramp value is the requested offset from 80 nits, rounded down
to whole nits. The displayed offset never drops below minus 16 nits.

Reviewers ignore frames inside a symmetric matching tolerance. Elsewhere
each visible strip contributes the squared difference in nits. Summing
these scores across frames accounts for both contrast and visible area.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    fps = rng.choice((24, 25, 30))
    fall = rng.randint(8, fps - 1)  # nits per second
    start = rng.randint(24, 32) * fps + rng.randrange(fps)
    strips = rng.randint(8, 16)
    tolerance = rng.randint(1, 4)
    shadow = rng.randint(8, 16)

    # Frame zero already shows the first strip.
    visible = ("if", "x", "<", 0, 1, -strips, ("+", "x", 1), strips)
    squared = ("if", "y", "<", 0, 1, shadow, shadow * shadow, ("*", "y", "y"))
    if rng.randrange(2):
        headroom = rng.randint(12, 21)
        squared = ("if", "y", ">", 0, 1, -headroom, headroom * headroom, squared)

    # Both clipping limits lie outside the tolerance, so this test can
    # use the requested offset before applying either display limit.
    mismatch = ("if", "y", "<=", 1, 0, -tolerance * tolerance, 0, squared)
    return n, -fall, start, fps, ("*", visible, mismatch)


def direct(n, a, b, d, expr):
    """Accumulate the displayed error frame by frame in integer units."""
    _, wipe, mismatch = expr
    strips = wipe[7]
    tolerance_squared = -mismatch[5]
    limits = mismatch[7]
    headroom = None
    if limits[2] == ">":
        headroom = -limits[5]
        limits = limits[7]
    minimum = -limits[5]

    score = 0
    level = b
    for frame in range(n):
        delta = level // d
        level += a
        if delta < minimum:
            delta = minimum
        elif headroom is not None and delta > headroom:
            delta = headroom
        error = delta * delta
        if error > tolerance_squared:
            visible = frame + 1 if frame < strips else strips
            score += visible * error
    return score
