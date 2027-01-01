"""Sum the outside volumes of stacked rectangular crates in cubic centimetres.

From the top down, each crate has a larger nominal size. Three fixed allowances
in centimetres turn that size into length, width and height. The total excludes
the air around the smaller crates. An empty stack has zero volume.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    first = rng.randint(0, 4)
    if distant:
        first += 10**10
    step = rng.randint(1, 3)
    stop = first + n * step
    length = rng.randint(1, 5)
    width = rng.randint(1, 5)
    height = rng.randint(1, 5)
    return first, stop, step, length, width, height


def total(first, stop, step, length, width, height):
    volume = 0
    for size in range(first, stop, step):
        volume += (size + length) * (size + width) * (size + height)
    return volume


def check(first, stop, step, length, width, height):
    """Expand the three dimensions in the zero-based crate number k.

    Each dimension grows by step times k. Sum the resulting cubic using
    the sums of k, k squared and k cubed from zero through n minus one.
    """
    n = len(range(first, stop, step))
    a, b, c = first + length, first + width, first + height
    linear = n * (n - 1) // 2
    squares = n * (n - 1) * (2 * n - 1) // 6
    cubes = linear * linear
    return (n * a * b * c
            + (a * b + a * c + b * c) * step * linear
            + (a + b + c) * step**2 * squares
            + step**3 * cubes)
