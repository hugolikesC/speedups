"""Synthetic battery inventory movements and compatible service options."""

from random import Random


def _shuffled(rng, rows):
    records = list(rows)
    rng.shuffle(records)
    return tuple(records)


def _active(rng):
    return 0 if rng.randrange(10) == 0 else 1


def generate(seed, n):
    """Return five inventory tables, their equality joins and the depot group."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    packs = max(1, n // rng.randrange(6, 13))
    families = max(1, n // rng.randrange(4, 9))
    depots = max(1, n // rng.randrange(36, 81))
    common = max(1, packs // 5)
    retired = n // rng.randrange(12, 25)

    # Signed change, pack, depot, lot. Retired packs lack catalog entries.
    def movements():
        for i in range(n):
            if i < retired:
                pack = packs + rng.randrange(common)
            else:
                pack = rng.randrange(common if rng.randrange(5) < 3 else packs)
            delta = rng.choice((-2, -1, -1, -1, 1, 1, 2))
            yield delta, pack, rng.randrange(depots), rng.randrange(1, 5)

    stock = _shuffled(rng, movements())

    # Each pack links to distinct device families. Families can share packs.
    fits = _shuffled(rng, (
        (_active(rng), family, pack, rng.randrange(1, 6))
        for pack in range(packs)
        for family in rng.sample(range(families), rng.randint(1, min(5, families)))
    ))
    models = _shuffled(rng, (
        (_active(rng), model, rng.randrange(1, 4), family)
        for family in range(families)
        for model in range(rng.randint(1, min(4, n)))
    ))

    # Service kits belong to a pack. Pickup slots belong to a depot.
    kits = _shuffled(rng, (
        (_active(rng), pack, kit, rng.randrange(1, 7))
        for pack in range(packs)
        for kit in range(rng.randint(1, min(3, n)))
    ))
    slots = _shuffled(rng, (
        (_active(rng), day, rng.randrange(2), depot)
        for depot in range(depots)
        for day in rng.sample(range(7), rng.randint(min(2, n), min(5, n)))
    ))

    edges = ((0, 1, 2), (1, 1, 3), (0, 1, 1), (0, 2, 3))
    return (stock, fits, models, kits, slots), edges, 2
