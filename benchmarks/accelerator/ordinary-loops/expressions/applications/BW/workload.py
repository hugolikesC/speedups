"""Count distinct sample pairs for mixed wooden and glass bead packs.

The shop cuts a length from the start of each numbered strand. One wooden
bead and one glass bead from the pack go on its display card. Different
quantities count as separate offers, even with the same display pair.
Each pack must meet a minimum bead count and a weight limit in milligrams.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    wood_mg = rng.randint(25, 60)
    glass_mg = rng.randint(95, 165)
    minimum = max(2, (n + h) * rng.randint(18, 32) // 100)
    stock_mg = n * wood_mg + h * glass_mg
    limit_mg = max(wood_mg + glass_mg, stock_mg * rng.randint(55, 73) // 100)
    return n + 1, h + 1, wood_mg, glass_mg, minimum, limit_mg


def total(wood_stop, glass_stop, wood_mg, glass_mg, minimum, limit_mg):
    return sum(
        wood * glass
        for wood in range(1, wood_stop)
        for glass in range(1, glass_stop)
        if wood + glass >= minimum and wood_mg * wood + glass_mg * glass <= limit_mg
    )


def check(wood_stop, glass_stop, wood_mg, glass_mg, minimum, limit_mg):
    pairs = 0
    for glass in range(1, glass_stop):
        # For fixed glass content, the allowed wooden counts are consecutive.
        first = max(1, minimum - glass)
        last = min(wood_stop - 1, (limit_mg - glass_mg * glass) // wood_mg)
        if last >= first:
            wood_choices = (last - first + 1) * (first + last) // 2
            pairs += glass * wood_choices
    return pairs
