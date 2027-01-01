"""Count promotions by visiting each occupied region and category once.

Build a single frequency table from the two columns. When processing a
group, every earlier product in its region belongs to a different category.
Pair the entire group with those products. Each eligible pair is counted
when its second group arrives, regardless of the order of the groups.
"""

from collections import Counter


def total(region_codes, categories):
    if len(region_codes) < 2 and len(region_codes) == len(categories):
        return 0
    groups = Counter(zip(region_codes, categories, strict=True))
    seen = {}
    pairs = 0
    for (region, _), size in groups.items():
        earlier = seen.get(region, 0)
        pairs += earlier * size
        seen[region] = earlier + size
    return pairs
