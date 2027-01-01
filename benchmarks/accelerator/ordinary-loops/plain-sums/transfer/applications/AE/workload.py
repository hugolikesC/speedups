"""Sum signed cubed deviations from a fixed reference, in ticks cubed.

The window contains n consecutive integer ticks beginning at first_tick.
The reference stays near zero even for a window far along the counter.
An empty window contributes zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_tick = rng.randint(1_000_000_000, 999_999_999_999)
    reference = rng.randint(-8, 8)
    return first_tick, n, reference


def total(first_tick, n, reference):
    # Consecutive squared triangular numbers differ by a cube.
    # Subtract the prefix just before the window from the one at its end.
    first = first_tick - reference
    last = first + n - 1
    before = (first - 1) * first // 2
    through = last * (last + 1) // 2
    return through**2 - before**2


def check(first_tick, n, reference):
    return sum((tick - reference) ** 3 for tick in range(first_tick, first_tick + n))
