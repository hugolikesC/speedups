"""A bakery ledger with reusable recipes, blend cards and lot allocations."""

from math import isqrt
from random import Random


def _postings(rng, n, recipe_count, trays):
    lines = isqrt(recipe_count)
    while n:
        # Consecutive bakes usually share a setup. Smaller recipe codes
        # represent staples that appear more often in the production plan.
        recipe = min(rng.randint(1, recipe_count), rng.randint(1, recipe_count))
        line = rng.randint(1, lines)
        capacity = rng.choice(trays)[3]
        for _ in range(rng.randint(1, 5)):
            if not n:
                return
            runs = rng.choice((0, 1, 1, 1, 1, 1, 1, 2, 2, 2))
            yield runs, recipe, line, capacity
            n -= 1
            if n and runs and rng.randrange(12) == 0:
                yield -runs, recipe, line, capacity
                n -= 1


def _lines(rng, n, cards, options, maximum):
    # Give each card its own lines, allowing different cards to share inputs.
    cap = min(maximum, n // cards, options)
    for card in range(1, cards + 1):
        size = rng.randint(min(2, cap), cap)
        chosen = rng.sample(range(1, options + 1), size)
        for step, part in enumerate(chosen, 1):
            yield card, part, step


def _allocations(rng, n, kits):
    lot = 0
    for kit in range(1, kits + 1):
        splits = min(n // kits, rng.choice((1, 1, 1, 2, 2, 3)))
        for _ in range(splits):
            lot += 1
            yield rng.randint(1, 2), lot, kit, rng.randint(1, 24)


def generate(seed, n):
    """Return tables, child edges and the production line grouping column."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer posting count from 1 through 8192")
    rng = Random(seed)
    scale = isqrt(n)
    recipes = min(scale, max(1, n // 6))
    blends = min(2 * scale, max(1, n // 5))
    kits = min(3 * scale, max(1, n // 3))

    # Tray scale, width, depth and number of pieces.
    trays = ((1, 400, 300, 12), (2, 600, 400, 24))[:n]
    batches = tuple(_postings(rng, n, recipes, trays))
    recipe_lines = tuple(
        (rng.randint(1, 2), blend, recipe, step)
        for recipe, blend, step in _lines(rng, n, recipes, blends, 6)
    )
    blend_lines = tuple(
        (rng.randint(1, 2), blend, step, kit)
        for blend, kit, step in _lines(rng, n, blends, kits, 5)
    )
    # Packet count, lot, ingredient kit and storage bin.
    allocations = tuple(_allocations(rng, n, kits))
    # Packet mass in 25 g units, supplier, lot and receipt week.
    lots = tuple(
        (rng.randint(1, 2), rng.randint(1, 12), lot, rng.randint(1, 52))
        for _, lot, _, _ in allocations
    )

    tables = batches, trays, recipe_lines, blend_lines, allocations, lots
    edges = ((0, 3, 3), (0, 1, 2), (2, 1, 1), (3, 3, 2), (4, 1, 2))
    return tables, edges, 2
