"""Score clock error as a synthetic target crosses a reference mark.

The target travels one millimetre per millisecond. Frame x is captured
x frame intervals after the crossing. Two sensor clocks report signed
tick numbers relative to the mark. Each floors its drifting timestamp
to the last whole tick, including for timestamps before the crossing.

When the clocks agree, the tracker uses the nominal time of that tick.
It measures the error from capture time in milliseconds and squares it.
At this speed the same number gives squared position error in mm².
A disagreement discards the frame and costs the square of a two-tick
reacquisition delay in milliseconds. The score adds all frame losses.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    tick = rng.choice((16, 32))
    interval = rng.randrange(3, tick, 2)
    scale = 1 << 20  # clock subdivisions per millisecond
    period = tick * scale

    # The clock initially behind runs faster. The unrounded readings cross
    # at frame gap*scale/(gain+loss), between frames 89000 and 159000.
    # The odd steps are coprime to the power-of-two period.
    gap = rng.randint(tick // 4, 5 * tick // 16)
    phase = rng.randint(-tick // 2, tick // 2 - gap)
    gain = rng.randrange(tick + 1, tick + tick // 2, 2)
    loss = rng.randrange(tick + 1, tick + tick // 2, 2)
    origin = phase * scale + scale // 2
    left = (interval * scale + gain, origin, period)
    right = (interval * scale - loss, origin + gap * scale, period)

    # In the first thousand frames neither drift reaches half a millisecond.
    # The common half-millisecond phase keeps both floors unchanged by drift.
    # The odd interval visits every residue modulo tick in each cycle, so
    # exactly gap frames per cycle disagree during that initial stretch.
    accepted = (0, 0, 0, interval**2, -2 * interval * tick, tick**2, 0, 0, 0, 0)
    missed = ((2 * tick)**2, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    return n, left, "==", right, accepted, missed


def direct(n, left, rel, right, yes, no):
    """Accumulate squared timing losses one frame at a time."""
    assert rel == "=="
    interval = isqrt(yes[3])
    tick = isqrt(yes[5])
    discarded = no[0]
    step_a, time_a, period_a = left
    step_b, time_b, period_b = right
    score = 0
    for x in range(n):
        first = time_a // period_a
        second = time_b // period_b
        if first == second:
            error = first * tick - x * interval
            score += error * error
        else:
            score += discarded
        time_a += step_a
        time_b += step_b
    return score
