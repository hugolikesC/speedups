"""Minimum parent-prefix bytes for possible relative links to shallower pages."""

from collections import Counter
from operator import itemgetter


SOURCE = "sum(3 * (origin[2] - target[2]) for origin in layout for target in layout2 if origin[2] > target[2])"


def direct(data):
    layout = data["layout"]
    layout2 = data["layout2"]
    return sum(
        3 * (origin[2] - target[2])
        for origin in layout
        for target in layout2 if origin[2] > target[2]
    )


def specialist(data):
    origins = data["layout"]
    targets = data["layout2"]
    if not origins or not targets:
        return 0

    depth = itemgetter(2)
    source_counts = Counter(map(depth, origins))
    if origins is targets:
        target_counts = source_counts
        levels = sorted(source_counts)
    else:
        target_counts = Counter(map(depth, targets))
        levels = sorted(source_counts.keys() | target_counts.keys())

    count = depth_sum = steps = 0
    for level in levels:
        # Only targets strictly below this numerical depth have entered.
        steps += source_counts.get(level, 0) * (level * count - depth_sum)
        new = target_counts.get(level, 0)
        count += new
        depth_sum += level * new
    return 3 * steps
