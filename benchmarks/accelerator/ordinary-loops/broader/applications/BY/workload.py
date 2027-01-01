"""Count possible two-item promotions in an unsorted store catalog.

Each position in the two lists identifies one product. A promotion must
pair products sold in the same region but in different categories. The
answer counts unordered pairs of products, even when several products
share the same region and category codes.
"""

from collections import Counter
from itertools import combinations
from math import comb
from random import Random


def generate(seed, n):
    rng = Random(seed)
    regions = rng.sample(range(100, 200), 24)
    large_markets = regions[:4]
    featured = {region: rng.randint(1, 16) for region in regions}
    region_codes = []
    categories = []
    for _ in range(n):
        # Larger markets carry more items. Each region favors one category.
        region = rng.choice(large_markets if rng.randrange(3) == 0 else regions)
        category = featured[region] if rng.randrange(4) == 0 else rng.randint(1, 16)
        region_codes.append(region)
        categories.append(category)
    return region_codes, categories


def total(region_codes, categories):
    by_region = Counter(region_codes)
    by_region_and_category = Counter(zip(region_codes, categories, strict=True))
    regional_pairs = sum(comb(size, 2) for size in by_region.values())
    same_category = sum(comb(size, 2) for size in by_region_and_category.values())
    return regional_pairs - same_category


def check(region_codes, categories):
    products = zip(region_codes, categories, strict=True)
    count = 0
    for (region_a, category_a), (region_b, category_b) in combinations(products, 2):
        if region_a == region_b and category_a != category_b:
            count += 1
    return count
