"""Calculate the total edging in metres for separate rectangular garden beds.

The starting dimensions and the increases between beds are whole metres.
Each bed needs edging on all four sides. No edges are shared, and an
empty garden needs no edging.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    length = rng.randint(3, 10)
    width = rng.randint(1, 3)
    length_step = rng.randint(1, 3)
    width_step = rng.randint(1, 2)
    return n, length, width, length_step, width_step


def total(n, length, width, length_step, width_step):
    first_perimeter = 2 * (length + width)
    # Bed k adds twice each step k times. The indices sum to n*(n-1)/2.
    growth = n * (n - 1) * (length_step + width_step)
    return n * first_perimeter + growth


def check(n, length, width, length_step, width_step):
    """Measure each bed before increasing the dimensions for the next one."""
    metres = 0
    for _ in range(n):
        metres += 2 * length + 2 * width
        length += length_step
        width += width_step
    return metres
