"""Sum the age of displayed frames on a simulated animation timeline.

A picture track and its transparency mask run at the same frame rate.
The mask clock trails by part of a frame. At each display refresh the
compositor shows the newest frame available on both tracks. Frame numbers
round down, including during the two frames of preroll before frame zero.

With f animation frames and r display refreshes per second, a tick lasts
1/(f*r) seconds. Each refresh advances f ticks and each frame spans r ticks.
Frame y starts at tick r*y. Measure its age from that tick to the current
picture clock. If the mask still shows the previous frame, displaying that
pair adds r ticks of age. Divide the total by n for mean age when n > 0.
"""

from math import gcd
from random import Random


def generate(seed, n):
    rng = Random(seed)
    fps = rng.choice((24, 25, 30, 48))
    refresh = rng.choice((60, 90, 120))
    phase = rng.randrange(-refresh // 2, refresh // 2)

    # Clock remainders visit a grid spaced by g every refresh/g steps.
    # Both sides of the lag threshold occur in every period of 2..24 steps.
    g = gcd(fps, refresh)
    lag = rng.randint(g, refresh - g)
    picture = (fps, phase, refresh)
    mask = (fps, phase - lag, refresh)
    aligned = (phase, fps, -refresh, 0, 0, 0, 0, 0, 0, 0)
    delayed = (phase + refresh, fps, -refresh, 0, 0, 0, 0, 0, 0, 0)
    return n, picture, "==", mask, aligned, delayed


def direct(n, left, rel, right, yes, no):
    """Simulate the two playheads and timestamp the frame actually shown."""
    advance, picture, frame_ticks = left
    mask = right[1]
    age = 0
    for x in range(n):
        latest = picture // frame_ticks
        if latest != mask // frame_ticks:
            latest -= 1
        age += picture - latest * frame_ticks
        picture += advance
        mask += advance
    return age
