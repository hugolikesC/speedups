"""Count delivery lines that need review because an item appears again.

Each line in the unsorted list carries one integer item identifier. Flag
every line whose identifier occurs on at least two lines, including the
first occurrence. For [42, 7, 42, 42], three lines need review. Empty
and single-line deliveries have no duplicates.
"""

from collections import Counter
from random import Random


def generate(seed, n):
    """Mix frequently ordered supplies with items from the full catalogue."""
    rng = Random(seed)
    catalogue_size = max(50, 2 * n)
    staple_count = max(5, catalogue_size // 100)
    staple_percent = rng.randint(10, 40)
    item_ids = []
    for _ in range(n):
        limit = staple_count if rng.randrange(100) < staple_percent else catalogue_size
        item_ids.append(1000 + rng.randrange(limit))
    return (item_ids,)


def total(item_ids):
    counts = Counter(item_ids)
    return sum(count for count in counts.values() if count > 1)


def check(item_ids):
    """Look for another copy of the identifier on each individual line."""
    return sum(1 for item in item_ids if item_ids.count(item) > 1)
