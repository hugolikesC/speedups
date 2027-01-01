"""Measure audio drift when an editing proxy uses the nominal video rate.

At nominal f frames per second the proxy advances its audio cursor by R/f
samples per frame. The picture runs at 1000*f/1001, so the reference cursor
advances by 1001*R/(1000*f). Starting a little ahead, the proxy loses
R/(1000*f) samples per frame. Floor the signed difference to whole samples.

For each frame score the squared number of samples outside a sync tolerance.
An editor gives one or two close-up shots extra weight because contact cues
are visible there. The sum helps compare proposed alignments of the same cut.
"""

from math import isqrt
from random import Random


def _shot(first, length, weight, rest):
    # A closed interval of frames, with both endpoints in the shot.
    last = first + length - 1
    return ("if", "x", "<=", 1, -first-last, first*last, weight, rest)


def generate(seed, n):
    rng = Random(seed)
    fps, rate = rng.choice(((24, 44100), (30, 44100), (30, 48000),
                            (60, 44100), (60, 48000), (60, 96000)))
    # Choose the initial lead and tolerance in tenths of a millisecond,
    # then set the two markers on the audio sample grid.
    lead = rate * rng.randint(16, 28) // 10000
    tolerance = rate * rng.randint(4, 10) // 10000
    d = 1000 * fps

    # The first close-up starts within half a second. A second, if present,
    # begins at least four seconds in, after the proxy has fallen behind.
    rest = 1
    if rng.randrange(2):
        rest = _shot(4*fps + rng.randint(0, fps//6),
                     rng.randint(fps//3, 2*fps//3), rng.randint(2, 5), rest)
    priority = _shot(rng.randint(fps//5, fps//2), rng.randint(fps, 2*fps),
                     rng.randint(2, 5), rest)

    ahead = ("-", "y", tolerance)
    behind = ("+", "y", tolerance)
    squared = ("if", "y", ">", 0, 1, 0, ("*", ahead, ahead), ("*", behind, behind))
    penalty = ("if", "y", ">", 1, 0, -tolerance*tolerance, squared, 0)
    return n, -rate, lead*d, d, ("*", priority, penalty)


def _bounds(shot):
    # The roots are precisely the editor's first and last frame numbers.
    twice_mid = -shot[4]
    span = isqrt(twice_mid*twice_mid - 4*shot[5])
    return (twice_mid-span)//2, (twice_mid+span)//2, shot[6]


def direct(n, a, b, d, expr):
    """Score each frame against the two edges of the allowed sync band."""
    _, priority, penalty = expr
    tolerance = isqrt(-penalty[5])
    first, last, weight = _bounds(priority)
    if priority[7] == 1:
        second, end, extra = n, n, 1
    else:
        second, end, extra = _bounds(priority[7])

    score = 0
    for frame in range(n):
        slip = (a*frame + b) // d
        excess = abs(slip) - tolerance
        if excess <= 0:
            continue
        loss = excess * excess
        if first <= frame <= last:
            loss *= weight
        elif second <= frame <= end:
            loss *= extra
        score += loss
    return score
