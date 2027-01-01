"""Measure caption displacement when two display cues disagree.

A 120 Hz cue track drives two banks of 50 Hz caption strips. Each bank
estimates its current frame tick from a calibration recording. The tick
is the number of whole frame periods since a common origin, including
a signed phase offset. Tick -1 is the last frame of the pre-roll.

The caption moves at constant speed. The main bank holds the position
from the start of its current frame. During a mismatch a reviewer scores
how far that position is from the intended position at the cue. Add the
squared error in pixels across the main strips at those cues only. The
second bank supplies only the comparison tick.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # A nominal 12 cues span 5 frames. The two recordings end 5 and
    # 7 cues short of a common window, missing 2 and 3 frames. Use
    # a nominal window of ten seconds or roughly one run if longer.
    blocks = max(100, n // 12)
    window = 12 * blocks - 5
    span = 12 * blocks - 7
    frames = 5 * blocks - 2
    observed = 5 * blocks - 3

    # Each phase is in units of 1/window or 1/span of a frame.
    # Put the two clocks about a quarter frame either side of zero.
    sign = rng.choice((-1, 1))
    phase = sign * rng.randint(5 * blocks // 2, 7 * blocks // 2)
    offset = -sign * rng.randint(5 * blocks // 2, 7 * blocks // 2)
    # The same motion in pixels per cue and pixels per nominal frame.
    scale = rng.randint(1, 4)
    params = dict(n=n, window=window, span=span, frames=frames,
                  observed=observed, phase=phase, offset=offset,
                  speed=5 * scale, pitch=12 * scale, strips=rng.randint(1, 8))
    source = (
        "sum((strips * (((speed * x) - (pitch * (((frames * x) + phase) // window)))**2)) "
        "for x in range(n) if (((frames * x) + phase) // window) != "
        "(((observed * x) + offset) // span))"
    )
    return source, params


def direct(params):
    n = params["n"]
    frames, window, phase = params["frames"], params["window"], params["phase"]
    observed, span, offset = params["observed"], params["span"], params["offset"]
    speed, pitch, strips = params["speed"], params["pitch"], params["strips"]
    total = 0
    for x in range(n):
        tick = (frames * x + phase) // window
        if tick != (observed * x + offset) // span:
            error = speed * x - pitch * tick
            total += strips * error * error
    return total
