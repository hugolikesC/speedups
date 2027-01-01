"""Measure the light distribution of a ramp on a virtual display.

The renderer fills column x from row zero through the level given by
its 23-bit fractional accumulator. A separate 17-bit preview estimates
the level at the adjacent column x+1. Both round down. A predicted rise
selects a brighter shade for the current column.

The score is the mixed spatial moment of light about the bottom left
corner. Each lit pixel contributes its brightness times both coordinates
of its center, measured in half pixels. The vertical coordinates in a
column of height k are 1, 3, ..., 2k-1 and sum to k squared.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    fine = 1 << 23
    coarse = 1 << 17
    # Stay near an odd number of sixteenths of a row per column.
    # The fine step lies strictly between coarse ticks. Rounding it to
    # the nearest coarse tick can make the preview gain or lose ground.
    nominal = rng.choice((5, 7, 9, 11)) * (fine//16)
    step = nominal + 64*rng.choice((-7, -3, -1, 1, 5, 9))
    step += rng.choice((-31, -23, -15, -7, 7, 15, 23, 31))
    guide = (step+32)//64
    phase = rng.randrange(coarse)
    bias = 64*phase
    normal = rng.randint(2, 6)
    high = normal + rng.randint(3, 9)
    params = {"n": n, "fine": fine, "coarse": coarse, "step": step,
              "guide": guide, "phase": phase, "bias": bias,
              "normal": normal, "high": high}
    source = (
        "sum(high * (2*x + 1) * (1 + ((step*x + bias)//fine))**2 "
        "if (step*x + bias)//fine < (guide*(x + 1) + phase)//coarse "
        "else normal * (2*x + 1) * (1 + ((step*x + bias)//fine))**2 "
        "for x in range(n))"
    )
    return source, params


def direct(params):
    n = params["n"]
    step, bias, fine = params["step"], params["bias"], params["fine"]
    guide, phase, coarse = params["guide"], params["phase"], params["coarse"]
    normal, high = params["normal"], params["high"]
    score = 0
    for x in range(n):
        level = (step*x + bias)//fine
        adjacent = (guide*(x+1) + phase)//coarse
        light = high if level < adjacent else normal
        height = level+1
        score += light*(2*x+1)*height*height
    return score
