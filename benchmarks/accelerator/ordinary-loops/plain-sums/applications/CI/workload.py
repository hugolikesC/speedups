"""Sum cubed end-to-end delays for a simulated read and write pipeline.

Each read delay is paired once with each write delay. A fixed handoff adds
a few nanoseconds to every pair. A stalled reader adds ten seconds to the
first stage alone. The sum in cubic nanoseconds is the numerator of the
third raw moment of latency. An empty grid contributes zero.
"""

from math import isqrt
from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    read_start = rng.randrange(5) + (10**10 if distant else 0)
    write_start = rng.randrange(5)
    read_step = rng.randint(1, 3)
    write_step = rng.randint(1, 3)
    handoff = rng.randint(1, 5)
    read_stop = read_start + rows * read_step
    write_stop = write_start + columns * write_step
    return (read_start, read_stop, read_step,
            write_start, write_stop, write_step, handoff)


def total(read_start, read_stop, read_step, write_start, write_stop, write_step, handoff):
    score = 0
    for read in range(read_start, read_stop, read_step):
        for write in range(write_start, write_stop, write_step):
            score += (read + write + handoff) ** 3
    return score


def check(read_start, read_stop, read_step, write_start, write_stop, write_step, handoff):
    rows = len(range(read_start, read_stop, read_step))
    columns = len(range(write_start, write_stop, write_step))
    if not rows or not columns:
        return 0

    # Reflection in the grid centre cancels odd powers of the deviation
    # from the mean. The mean cube is mean**3 + 3 * mean * variance.
    # The two equally spaced axes contribute independent variances.
    twice_mean = (2 * (read_start + write_start + handoff)
                  + (rows - 1) * read_step + (columns - 1) * write_step)
    variance_times_12 = ((rows**2 - 1) * read_step**2
                         + (columns**2 - 1) * write_step**2)
    return rows * columns * twice_mean * (twice_mean**2 + variance_times_12) // 8
