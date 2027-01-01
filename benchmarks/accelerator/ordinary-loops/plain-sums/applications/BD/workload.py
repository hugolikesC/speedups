"""Count cells processed across a series of cubic simulation grids.

At resolution k the solver includes k cells per axis plus a fixed number
of extra cells on each positive face for boundary data. A grid therefore
has edge length k + margin. The total counts all cells across the runs,
including boundary cells. The distant series begins ten billion levels
later and retains the same margin, spacing and number of runs.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    start = rng.randint(0, 4)
    step = rng.randint(1, 3)
    margin = rng.randint(1, 5)
    if distant:
        start += 10**10
    stop = start + step * n
    return start, stop, step, margin


def total(start, stop, step, margin):
    return sum((level + margin) ** 3 for level in range(start, stop, step))


def check(start, stop, step, margin):
    # For F(x) = (x * (x - step))**2, the difference F(x + step) - F(x)
    # equals 4 * step * x**3. All interior terms cancel in the sum.
    first = start + margin
    end = stop + margin
    upper = (end * (end - step)) ** 2
    lower = (first * (first - step)) ** 2
    return (upper - lower) // (4 * step)
