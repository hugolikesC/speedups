"""Price a series of solid resin sample cubes with one printed face each.

Side lengths progress in whole millimetres. Resin costs microcredits per
cubic millimetre and printing costs microcredits per square millimetre.
The result is the total in microcredits for one cube of each size. The
distant sizes test the arithmetic far beyond practical print dimensions.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    first = rng.randint(1, 4)
    step = rng.randint(1, 3)
    resin_price = rng.randint(1, 5)
    print_price = rng.randint(1, 5)
    if distant:
        first += 10**10
    stop = first + n * step
    return first, stop, step, resin_price, print_price


def total(first, stop, step, resin_price, print_price):
    cost = 0
    for side in range(first, stop, step):
        cost += resin_price * side**3 + print_price * side**2
    return cost


def check(first, stop, step, resin_price, print_price):
    """Pair the smallest and largest sides around their common midpoint."""
    n = len(range(first, stop, step))
    twice_mid = 2 * first + (n - 1) * step
    # Write 2*side = twice_mid + d. Symmetry cancels d and d**3.
    # The sum of d**2 over these evenly spaced offsets is n*spread/3.
    spread = (n * n - 1) * step * step
    area = n * (3 * twice_mid**2 + spread) // 12
    volume = n * twice_mid * (twice_mid**2 + spread) // 8
    return resin_price * volume + print_price * area
