"""Price the inspection of a tapered stack of square LED panels.

The top panel sits at level zero. Each level below it adds a fixed number
of centimetres to the side length. Each square centimetre holds one LED.
To test light leakage, the inspector lights each LED in turn and measures
every other cell on that panel. A reading costs rate microcredits, and each
panel incurs a setup fee in the same units. The total covers the stack.
Very tall synthetic stacks exercise the arithmetic beyond physical sizes.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    bottom = 1 - n
    top_side = rng.randint(4, 24)
    step = rng.randint(1, 3)
    rate = rng.randint(1, 9)
    setup = rng.randint(40, 300)
    return bottom, top_side, step, rate, setup


def total(bottom, top_side, step, rate, setup):
    cost = 0
    for level in range(bottom, 1):
        side = top_side - level * step
        area = side**2
        cost += setup + rate * (area**2 - area)
    return cost


def check(bottom, top_side, step, rate, setup):
    # Count down from the top. For depths 0 through n-1, sum powers of
    # depth and use the binomial expansion of (top_side + step * depth).
    n = 1 - bottom
    s1 = n * (n - 1) // 2
    s2 = n * (n - 1) * (2 * n - 1) // 6
    s3 = s1**2
    s4 = n * (n - 1) * (2 * n - 1) * (3 * n**2 - 3 * n - 1) // 30
    a = top_side
    cells = n * a**2 + 2 * a * step * s1 + step**2 * s2
    pairs = (
        n * a**4
        + 4 * a**3 * step * s1
        + 6 * a**2 * step**2 * s2
        + 4 * a * step**3 * s3
        + step**4 * s4
    )
    # Remove one self-pair per LED, retaining both directions for each pair.
    return n * setup + (pairs - cells) * rate
