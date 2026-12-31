"""Measure how unevenly incoming document links are distributed."""

from collections import Counter
from operator import itemgetter


SOURCE = "sum(higher[3] - lower[3] for higher in counts for lower in counts2 if higher[3] > lower[3])"


def direct(data):
    counts = data["counts"]
    counts2 = data["counts2"]
    return sum(higher[3] - lower[3] for higher in counts for lower in counts2 if higher[3] > lower[3])


def specialist(data):
    counts = data["counts"]
    counts2 = data["counts2"]
    if not counts or not counts2:
        return 0

    incoming = itemgetter(3)
    higher = Counter(map(incoming, counts))
    if counts is counts2:
        lower = higher
        levels = sorted(higher)
    else:
        lower = Counter(map(incoming, counts2))
        levels = sorted(higher.keys() | lower.keys())

    pages = links = total = 0
    for level in levels:
        # Only second-table pages strictly below this level are in the prefix.
        total += higher.get(level, 0) * (level * pages - links)
        copies = lower.get(level, 0)
        pages += copies
        links += copies * level
    return total
