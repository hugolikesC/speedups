"""Score the alignment of an icon sliding left across a simulated display.

The signed offset of its left edge shrinks toward a guide and then becomes
negative as the icon overshoots. Frame x uses the pixel column containing
the edge, so even a fraction of a pixel left of the guide gives column -1.
Long traces extend this motion in layout coordinates before screen clipping.

The smoothing cost is twice the Huber loss in squared pixels. Small errors
cost their square. Beyond the tolerance the cost grows linearly on either
side, limiting the influence of distant frames. The frame weight rises by
one per frame as the icon gains focus, then holds until focus ends or the
trace stops. The score is the sum of these weighted costs.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    units = rng.choice((8, 16, 32))  # Subpixels per pixel.
    speed = rng.randint(units // 4, 3 * units // 4)
    radius = rng.randint(2, 6)
    cue = rng.randint(32, 80)
    # At full focus the edge is still just to the right of the guide.
    initial = speed * cue + rng.randrange(units, (radius + 1) * units)

    start = cue - rng.randint(6, 18)
    ramp = ("+", 1, ("-", "x", start))
    hold = 1 + cue - start
    if rng.randrange(2):
        release = cue + rng.randint(36, 60)
        hold = ("if", "x", "<", 0, 1, -release, hold, 1)
    rising = ("if", "x", "<", 0, 1, -cue, ramp, hold)
    weight = ("if", "x", "<=", 0, 1, -start, 1, rising)

    distance = ("if", "y", "<", 0, 1, 0, ("-", 0, "y"), "y")
    outer = ("-", ("*", 2 * radius, distance), radius * radius)
    loss = ("if", "y", "<=", 1, 0, -radius * radius, ("*", "y", "y"), outer)
    return n, -speed, initial, units, ("*", weight, loss)


def direct(n, a, b, d, expr):
    """Read the focus schedule once and score each frame at pixel resolution."""
    _, weight, loss = expr
    start = -weight[5]
    cue = -weight[7][5]
    hold = weight[7][7]
    if type(hold) is tuple:
        release, peak = -hold[5], hold[6]
    else:
        release, peak = n, hold
    radius = loss[7][1][1] // 2

    score = 0
    for frame in range(n):
        distance = abs((a * frame + b) // d)
        if distance <= radius:
            cost = distance * distance
        else:
            cost = radius * (2 * distance - radius)
        if frame <= start or frame >= release:
            score += cost
        elif frame < cue:
            score += cost * (1 + frame - start)
        else:
            score += cost * peak
    return score
