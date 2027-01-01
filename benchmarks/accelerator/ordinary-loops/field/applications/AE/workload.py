"""Count product labels printed more often today than yesterday.

Each integer identifies the product on one printed tag. A label counts once
if its number of tags increased, even if it first appeared today. Unchanged
counts contribute nothing. The answer is a number of distinct labels.
"""

from collections import Counter
from random import Random


def generate(seed, n):
    """Simulate n tags per day as some products rotate into the shop's catalog."""
    rng = Random(seed)
    catalog = max(4, n // 8)
    featured = max(1, catalog // 10)
    rotation = max(1, catalog // 20)

    def batch(offset):
        tags = []
        for _ in range(n):
            # One in three draws on average uses just the featured products.
            pool = featured if rng.randrange(3) == 0 else catalog
            tags.append(offset + rng.randint(1, pool))
        return tags

    return batch(0), batch(rotation)


def total(yesterday, today):
    # Counter subtraction keeps only labels with a positive difference.
    return len(Counter(today) - Counter(yesterday))


def check(yesterday, today):
    increases = 0
    for label in set(today):
        if today.count(label) > yesterday.count(label):
            increases += 1
    return increases
