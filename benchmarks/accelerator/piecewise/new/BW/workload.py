"""Weight early and late taps when calibrating a rhythm training drill."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    cue = n * rng.randint(40, 59) // 100
    close = rng.randint(3, 8)
    wide = close + rng.randint(8, 19)
    near_points = rng.randint(30, 40)
    partial_points = rng.randint(10, 16)
    miss_points = -rng.randint(2, 6)
    early, late = (2, 1) if rng.getrandbits(1) else (1, 2)

    # The calibration sweep samples one tap per millisecond. Give extra
    # weight to the side of the cue targeted by this training drill.
    weight = ("if", "<", 0, 1, -cue, early, late)
    center = cue * cue
    slope = -2 * cue
    partial = ("if", "<", 1, slope, center - wide * wide, partial_points, miss_points)
    bands = ("if", "<=", 1, slope, center - close * close, near_points, partial)
    scoring = ("if", "==", 1, slope, center, 100, ("*", weight, bands))
    return n, scoring


def direct(n, expr):
    _, _, _, _, center, perfect, weighted = expr
    _, weight, bands = weighted
    cue = -weight[4]
    early, late = weight[5:]
    inner_squared = center - bands[4]
    near, outer = bands[5:]
    outer_squared = center - outer[4]
    partial, miss = outer[5:]

    total = 0
    for x in range(n):
        delta = x - cue
        if delta == 0:
            total += perfect
            continue
        squared = delta * delta
        if squared <= inner_squared:
            points = near
        elif squared < outer_squared:
            points = partial
        else:
            points = miss
        total += points * (early if delta < 0 else late)
    return total
