"""Add up cable quotes for markers along a surveyed rail corridor.

Each candidate marker has a position in millimetres from the same fixed
origin. A quote covers a cable from that origin to the marker and a fixed
termination fee. The planning report sums the independent quotes in
microdollars. Even the first quote includes the length before the survey
window. Very large windows are synthetic arithmetic tests.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(100_000_000, 250_000_000)
    spacing = 5 * rng.randint(2, 18)
    # The surveyed section can end anywhere after its last marker and
    # up to the next one, which the half-open window excludes.
    stop = first + n * spacing
    if n:
        stop -= rng.randrange(spacing)
    rate = rng.randint(2, 9)  # microdollars per millimetre
    termination = rng.randint(10, 75) * 1_000_000
    return first, stop, spacing, rate, termination


def total(first, stop, spacing, rate, termination):
    return sum(position * rate + termination
               for position in range(first, stop, spacing))


def check(first, stop, spacing, rate, termination):
    """Pair the shortest cable with the longest to get twice the mean length."""
    if stop <= first:
        return 0
    count = 1 + (stop - 1 - first) // spacing
    last = first + (count - 1) * spacing
    millimetres = count * (first + last) // 2
    return millimetres * rate + count * termination
