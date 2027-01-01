"""Count distinct unordered pairs of item values that sum to a target.

Each item has a nonnegative integer value. A pair uses two different
items. For example, [1, 2, 2, 3, 3] gives two pairs for target 4,
namely (1, 3) and (2, 2). The extra copy of 3 adds no new pair.
"""

from collections import Counter
from itertools import combinations
from random import Random


def generate(seed, n):
    rng = Random(seed)
    values = [rng.randrange(256) for _ in range(n)]
    return values, rng.randint(0, 510)


def total(values, target):
    counts = Counter(values)
    pairs = 0
    for value, count in counts.items():
        other = target - value
        if value < other and other in counts:
            pairs += 1
        elif value == other and count >= 2:
            pairs += 1
    return pairs


def check(values, target):
    """Enumerate pairs of positions in sorted order and deduplicate by value."""
    return len({(a, b) for a, b in combinations(sorted(values), 2)
                if a + b == target})
