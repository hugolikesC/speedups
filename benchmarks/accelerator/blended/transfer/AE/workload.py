"""Score a light's alignment with a marked cue on a rotating stage.

A synthetic rehearsal starts with the light ahead of the cue. Its relative
phase decreases at a fixed number of encoder ticks per second. At each
video frame the recorder rounds down to a whole tick, even behind the cue.
A tick is a tenth of a degree. Phase is unwrapped so a whole turn of lag
still counts as a missed cue. Long runs extrapolate this drift.

Each frame contributes the squared distance in ticks outside the allowed
band around zero. A close shot gives the miss three or five times the
weight of a wide shot. A cut changes that weight immediately. A dissolve
interpolates it from the wide weight at the cue frame to the close weight
at the end of the transition. Dividing the reported score by 12 gives the
weighted sum in squared ticks.
"""
from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    fps = rng.choice((24, 25, 30))
    drift = rng.randint(6, 13)
    phase = rng.randint(28, 43) * fps + rng.randrange(fps)
    radius = rng.randint(2, 6)

    cue = rng.randint(fps // 4, fps // 2)
    duration = rng.choice((0, 6, 12, 24))
    wide = 12
    close = rng.choice((36, 60))
    after = close
    if duration:
        # Each allowed duration divides both possible weight changes.
        step = (close - wide) // duration
        ramp = ("+", wide, ("*", step, ("-", "x", cue)))
        after = ("if", "x", "<", 0, 1, -(cue + duration), ramp, close)
    weight = ("if", "x", "<", 0, 1, -cue, wide, after)

    ahead = ("-", "y", radius)
    behind = ("+", "y", radius)
    outside = ("if", "y", "<", 0, 1, 0,
               ("*", behind, behind), ("*", ahead, ahead))
    miss = ("if", "y", "<=", 1, 0, -radius * radius, 0, outside)
    return n, -drift, phase, fps, ("*", weight, miss)


def direct(n, a, b, d, expr):
    _, weight, miss = expr
    radius = isqrt(-miss[5])
    cue = -weight[5]
    wide, after = weight[6:]
    if type(after) is tuple:
        end = -after[5]
        close = after[7]
        step = (close - wide) // (end - cue)
    else:
        end, close, step = cue, after, 0

    phase = b
    score = 0
    for frame in range(n):
        distance = abs(phase // d) - radius
        phase += a
        if distance <= 0:
            continue
        if frame < cue:
            gain = wide
        elif frame < end:
            gain = wide + (frame - cue) * step
        else:
            gain = close
        score += gain * distance * distance
    return score
