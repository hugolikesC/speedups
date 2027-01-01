"""Measure the spread of a resampled audio selection around an edit cue.

The cue lies 10 milliseconds into the source clip. Each output frame uses
the most recent source frame at or before its timestamp. Sum the squared
distances of these source positions from the cue in source frames squared.
Repeated frames contribute once per use. Skipped frames contribute nothing.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    source, output = rng.choice((
        (44100, 48000), (48000, 44100), (32000, 44100),
        (96000, 44100), (48000, 32000), (88200, 48000),
    ))
    # Start within five milliseconds of the clip origin. The exact start
    # is b/output source frames. Negative positions refer to retained
    # audio immediately before the clip.
    margin = source * output // 200
    b = rng.randint(-margin, margin)

    # Every source rate here places the cue on an exact frame.
    cue = source // 100
    c = (cue * cue, 0, -2 * cue, 0, 0, 1, 0, 0, 0, 0)
    return n, source, b, output, c


def direct(n, a, b, d, c):
    cue = -c[2] // 2
    total = 0
    for x in range(n):
        frame = (a * x + b) // d
        distance = frame - cue
        total += distance * distance
    return total
