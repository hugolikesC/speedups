"""Calculate the value in cents of nameplates punched from n metal strips.

Each strip is longer than the previous one by a fixed number of millimetres.
The punch pitch equals the plate width plus the scrap gap between neighbours.
Neither end needs a gap. A strip narrower than one plate contributes nothing,
and an empty run earns zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = rng.randint(30, 90)
    gap = rng.randint(1, 5)
    first_length = rng.randint(width // 2, 4 * width)
    increment = rng.randint(1, 15)
    price = rng.randint(12, 85)
    return n, first_length, increment, gap, width + gap, price


def total(n, first_length, increment, gap, pitch, price):
    length = first_length
    plates = 0
    for t in range(n):
        plates += (length + gap) // pitch
        length += increment
    return plates * price


def check(n, first_length, increment, gap, pitch, price):
    """For each punch position, count strips long enough to reach its right edge."""
    if n == 0:
        return 0
    width = pitch - gap
    longest = first_length + (n - 1) * increment
    cents = 0
    for edge in range(width, longest + 1, pitch):
        first_strip = max(0, (edge - first_length + increment - 1) // increment)
        cents += (n - first_strip) * price
    return cents
