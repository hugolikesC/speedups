"""Count batch changes between consecutive cartons on a packing line.

Each label is an integer batch ID in arrival order. The first carton
establishes the initial batch. Returning to a previous batch counts as
another change, and an empty line has no changes.
"""

from itertools import groupby
from random import Random


def generate(seed, n):
    """Sample n cartons from deliveries of up to twelve from one batch each."""
    rng = Random(seed)
    labels = []
    while len(labels) < n:
        batch = rng.randint(1, 64)
        size = min(rng.randint(1, 12), n - len(labels))
        labels.extend([batch] * size)
    return (labels,)


def total(labels):
    """Each consecutive run after the first begins at a transition."""
    if not labels:
        return 0
    return sum(1 for _ in groupby(labels)) - 1


def check(labels):
    """Compare each carton directly with its predecessor."""
    return sum(labels[i] != labels[i - 1] for i in range(1, len(labels)))
