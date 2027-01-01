"""Monthly rent in cents for an archive that adds a fixed number of GiB.

The minimum fee includes account service and one storage block. Each
additional block costs a full month's rent, even if only one GiB is used.
Month zero is the first bill. Long runs extrapolate the same tariff.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    block = rng.choice((128, 256, 512, 1024))
    growth = rng.randint(block // 24, block // 6)
    # The first block has room for up to five more monthly uploads.
    opening = block - rng.randint(0, 5) * growth
    rent = block * rng.randint(1, 4)
    minimum = rent + rng.randint(100, 500)

    # For positive usage, (used - 1) // block counts extra blocks.
    # Filling a block exactly leaves the bill unchanged until the next upload.
    charges = (minimum, 0, rent, 0, 0, 0, 0, 0, 0, 0)
    return n, growth, opening - 1, block, charges


def direct(n, a, b, d, c):
    """Round total occupied capacity upward before applying the tariff."""
    opening = b + 1
    minimum, rent = c[0], c[2]
    total = 0
    for month in range(n):
        used = opening + month * a
        blocks = (used + d - 1) // d
        total += minimum
        if blocks > 1:
            total += (blocks - 1) * rent
    return total
