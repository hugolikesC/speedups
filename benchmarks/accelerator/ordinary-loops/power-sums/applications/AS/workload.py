"""Score a calibration sweep on a scale for bulk grain.

Test loads increase by equal milligram steps from near zero. The score
for each weighing is a fixed handling charge in points plus the fourth
power of its deviation from the sweep mean in half-milligrams. These
units keep even a midpoint between two integer readings exact. The sum
emphasizes extreme readings. An empty sweep costs zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(0, 9)
    spacing = rng.randint(1, 12)
    stop = first + n * spacing
    twice_mean = first + (stop - spacing) if n else 0
    handling = rng.randint(1, 25)
    return first, stop, spacing, twice_mean, handling


def total(first, stop, spacing, twice_mean, handling):
    score = 0
    for load in range(first, stop, spacing):
        deviation = 2 * load - twice_mean
        score += (deviation ** 2) ** 2 + handling
    return score


def check(first, stop, spacing, twice_mean, handling):
    # Write each deviation as shift + spacing * (2*j - n + 1).
    # The centred indices pair off with their negatives. Their odd powers
    # sum to zero, and expanding the even powers gives the sums below.
    n = len(range(first, stop, spacing))
    # The shift vanishes when the supplied centre is the exact mean.
    shift = 2 * first + (n - 1) * spacing - twice_mean
    squares = n * (n * n - 1) // 3
    fourths = n * (n * n - 1) * (3 * n * n - 7) // 15
    return (
        spacing ** 4 * fourths
        + 6 * shift ** 2 * spacing ** 2 * squares
        + n * (shift ** 4 + handling)
    )
