"""Measure a rasterized edge against a vertical alignment guide.

Column k covers horizontal positions from k inclusive to k+1 exclusive.
An edge just left of zero therefore falls in column -1. Each scanline
contributes the squared distance from its column to the guide, in square pixels.
"""

import random as _random


SOURCE = "sum(((step*x + start)//scale - guide)**2 for x in range(n))"


def generate(seed, n):
    rng = _random.Random(seed)
    scale = rng.choice((64, 128, 256, 512, 1024))
    guide = rng.randint(-512, 512)
    # The edge starts within three pixels of the guide. Both start and
    # the signed horizontal step per scanline use subpixel units.
    start = guide * scale + rng.randint(-3 * scale, 3 * scale)
    step = rng.choice((-1, 1)) * rng.randint(1, scale // 8)
    return dict(n=n, step=step, start=start, scale=scale, guide=guide)


def typed(params):
    guide = params["guide"]
    # For column y, expand (y - guide) squared.
    c = (guide * guide, 0, -2 * guide, 0, 0, 1, 0, 0, 0, 0)
    return params["n"], params["step"], params["start"], params["scale"], c


def direct(params):
    step, start = params["step"], params["start"]
    scale, guide = params["scale"], params["guide"]
    total = 0
    for x in range(params["n"]):
        column = (step * x + start) // scale
        distance = column - guide
        total += distance * distance
    return total
