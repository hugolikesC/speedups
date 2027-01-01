"""Score camera slider tracking against a target moving across the image.

Coordinates use 256 units per pixel. The tracker reports whole pixels.
Frame zero anchors the calibration. Each later squared error is weighted
by elapsed frames so drift near the end of the shot matters more.
"""

import random as _random


SOURCE = "sum(x * (scale * ((drive*x + phase)//scale) - (speed*x + start))**2 for x in range(n))"


def generate(seed, n):
    rng = _random.Random(seed)
    scale = 256
    speed = rng.choice((-1, 1)) * rng.randint(48, 222)
    start = rng.randint(-127, 127)
    drive = speed + rng.randint(-2, 2)
    # A small alignment offset and a half-pixel shift implement nearest
    # pixel rounding, with ties toward the larger coordinate in either pan.
    phase = start + rng.randint(-8, 8) + scale // 2
    return dict(n=n, scale=scale, speed=speed, start=start, drive=drive, phase=phase)


def typed(params):
    d, s, t = params["scale"], params["speed"], params["start"]
    # Multiply the square of d*y - s*x - t by the frame index.
    c = (0, t*t, 0, 2*s*t, -2*d*t, 0, s*s, -2*d*s, d*d, 0)
    return params["n"], params["drive"], params["phase"], d, c


def direct(params):
    scale, speed = params["scale"], params["speed"]
    target, observed = params["start"], params["phase"]
    drive = params["drive"]
    score = 0
    for frame in range(params["n"]):
        pixel = observed // scale
        error = pixel * scale - target
        score += frame * error * error
        target += speed
        observed += drive
    return score
