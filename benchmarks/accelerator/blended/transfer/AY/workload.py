"""Score frame drift when a theatre replays a timed cue document.

Each page should appear a fixed number of display frames after the last.
The imported track starts late and its cue spacing has been resampled by
a factor of 1000/1001. Playback uses the frame at or immediately before
each imported timestamp. An offset above zero means the page appears late.
A negative offset means the page appears early.

The rehearsal score sums squared frame offsets. A tightly timed scene has
higher weight. Missing a symmetric frame tolerance also raises the weight.
Some scripts assign an extra penalty to premature reveals outside tolerance.
Very long schedules extend the same timing model for arithmetic tests.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    ticks = 1001
    gap = rng.choice((48, 60, 72, 90, 96, 120, 144, 150, 180, 240))
    delay = rng.randint(5, 9) * ticks
    if rng.randrange(2):
        delay += rng.randrange(1, ticks)

    opening = rng.randint(10, 32)
    closing = opening + rng.randint(24, 40)
    scene = ("if", "x", "<=", 1, -(opening+closing), opening*closing,
             rng.randint(2, 5), 1)

    tolerance = rng.randint(1, 3)
    penalty = rng.randint(2, 4)
    if rng.randrange(2):
        penalty = ("if", "y", "<", 0, 1, 0, penalty + rng.randint(1, 3), penalty)
    severity = ("if", "y", ">", 1, 0, -tolerance*tolerance, penalty, 1)
    score = ("*", scene, ("*", ("*", "y", "y"), severity))

    # The scheduled frame is gap*x. The imported timestamp advances by
    # 1000*gap ticks, losing gap ticks per cue against the schedule.
    return n, -gap, delay, ticks, score


def direct(n, a, b, d, expr):
    _, scene, weighted = expr
    _, _, _, _, linear, constant, emphasis, _ = scene
    length = isqrt(linear*linear - 4*constant)
    opening = (-linear - length) // 2
    closing = opening + length
    severity = weighted[2]
    tolerance = isqrt(-severity[5])
    penalty = severity[6]
    if type(penalty) is tuple:
        early, late = penalty[6], penalty[7]
    else:
        early = late = penalty

    planned = 0
    timestamp = b
    gap = -a
    score = 0
    for x in range(n):
        shown = timestamp // d
        drift = shown - planned
        weight = emphasis if opening <= x <= closing else 1
        if drift < -tolerance:
            weight *= early
        elif drift > tolerance:
            weight *= late
        score += weight * drift * drift
        planned += gap
        timestamp += 1000 * gap
    return score
