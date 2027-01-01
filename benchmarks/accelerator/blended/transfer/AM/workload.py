"""Score pixel snapping as a sprite moves left across a vertical guide.

The guide is pixel zero. Positions use integer subpixel ticks, with d ticks
per pixel. The renderer snaps an anchor to the nearest pixel, breaking
half-pixel ties to the right even on the negative side of the guide.

The editor totals squared errors in ticks. Frames between two review marks
around the crossing carry extra weight. A snapped anchor within the guide
band has a separate multiplier, which some layouts increase near the center.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    d = rng.choice((8, 16, 32))
    speed = rng.randrange(d // 4 + 1, d, 2)
    start = rng.randint(18, 52) * d + rng.randrange(d)
    crossing = (start + speed // 2) // speed

    begin = crossing - rng.randint(3, 10)
    end = crossing + rng.randint(3, 12)
    # (x - begin)*(x - end) <= 0 includes both marked frames.
    window = ("if", "x", "<=", 1, -begin-end, begin*end, rng.randint(2, 5), 1)

    radius = rng.randint(4, 8)
    band = rng.randint(2, 4)
    if rng.randrange(2):
        core = rng.randint(1, 3)
        band = ("if", "y", "<=", 1, 0, -core*core, band + rng.randint(1, 3), band)
    guide = ("if", "y", "<=", 1, 0, -radius*radius, band, 1)

    ideal = ("-", start, ("*", speed, "x"))
    error = ("-", ("*", d, "y"), ideal)
    score = ("*", ("*", error, error), ("*", window, guide))
    return n, -speed, start + d // 2, d, score


def direct(n, a, b, d, expr):
    """Calculate the signed rounding error from each frame's pixel remainder."""
    _, window, guide = expr[2]
    span = isqrt(window[4]**2 - 4*window[5])
    begin = (-window[4] - span) // 2
    end = begin + span
    radius = isqrt(-guide[5])
    band = guide[6]
    if isinstance(band, tuple):
        core = isqrt(-band[5])
        center_weight, band_weight = band[6:]
    else:
        core = -1
        center_weight = band_weight = band

    start = b - d // 2
    total = 0
    for x in range(n):
        ideal = start + a*x
        pixel, remainder = divmod(ideal, d)
        if 2*remainder >= d:
            pixel += 1
        error = pixel*d - ideal
        weight = window[6] if begin <= x <= end else 1
        distance = abs(pixel)
        if distance <= radius:
            weight *= center_weight if distance <= core else band_weight
        total += weight * error * error
    return total
