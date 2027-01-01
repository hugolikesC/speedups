"""Count exercise break seconds scheduled by a desk timer.

Each ten-minute work block ends with a stretch. Every few blocks a walk
replaces the stretch. The timer resumes with some blocks already completed
since the last walk. Count only the breaks after the next n blocks, including
the break after the final block.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    period = rng.randint(3, 6)
    completed = rng.randrange(period)
    stretch_seconds = rng.randrange(10, 31, 5)
    walk_seconds = rng.randrange(60, 121, 15)
    return n, period, completed, stretch_seconds, walk_seconds


def total(n, period, completed, stretch_seconds, walk_seconds):
    total = 0
    for i in range(n):
        if (i + completed + 1) % period == 0:
            total += walk_seconds
        else:
            total += stretch_seconds
    return total


def check(n, period, completed, stretch_seconds, walk_seconds):
    # Each complete cycle replaces one of the n ordinary stretches.
    walks = (completed + n) // period
    return n * stretch_seconds + walks * (walk_seconds - stretch_seconds)
