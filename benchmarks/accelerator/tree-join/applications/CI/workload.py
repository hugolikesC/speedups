"""Weekly menu revisions and sourcing options for a central kitchen."""

from math import isqrt
from random import Random


def generate(seed, n):
    """Build a menu, ingredient lines, supplier offers, servings and delivery slots."""
    if not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 menu entries")
    rng = Random(seed)
    recipes = max(1, n // 6)
    pantry = max(1, n // 4)
    vendors = max(1, min(n // 3, isqrt(n)))

    # Six counters per day. A featured dish recurs during each week.
    menu = []
    for i in range(n):
        if i % 42 == 0:
            featured = rng.randrange(recipes)
        recipe = featured if rng.randrange(3) == 0 else rng.randrange(recipes)
        change = rng.choice((-2, -1, 0, 1, 1, 1, 1, 2))
        menu.append((change, i % 6, recipe, i // 42))

    lines = []
    servings = []
    for recipe in range(recipes):
        count = min(pantry, rng.randint(3, 6))
        ingredients = rng.sample(range(pantry), count)
        # A seasonal garnish can have no current supplier offer.
        if count > 1 and rng.randrange(5) == 0:
            ingredients[-1] = pantry + rng.randrange(8)
        for line, ingredient in enumerate(ingredients):
            lines.append((rng.randint(1, 2), ingredient, line, recipe))
        for size in range(min(n, rng.randint(1, 2))):
            servings.append((size + 1, recipe, size, rng.randrange(4)))

    offers = []
    for ingredient in range(pantry):
        count = min(vendors, rng.randint(1, 4))
        for vendor in rng.sample(range(vendors), count):
            offers.append((1, vendor, ingredient, len(offers)))

    slots = []
    for vendor in range(vendors):
        for slot in rng.sample(range(10), min(n, rng.randint(1, 3))):
            slots.append((1, slot % 2, vendor, slot // 2))

    tables = tuple(menu), tuple(lines), tuple(offers), tuple(servings), tuple(slots)
    edges = ((0, 2, 3), (1, 1, 2), (0, 2, 1), (2, 1, 2))
    return tables, edges, 3
