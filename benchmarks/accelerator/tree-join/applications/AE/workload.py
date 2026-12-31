"""Rental bike service tickets and compatible stock lots at local workshops."""

from random import Random


def _inventory(rng, hubs, budget, offset, families, limit):
    # Bound each hub's contribution to both tables even for tiny fleets.
    kinds = min(families, budget)
    variants = min(limit, budget // kinds)
    batches = min(limit, budget // (kinds * variants))
    catalog = []
    lots = []
    for hub in range(hubs):
        for kind in range(kinds):
            fit = 8 * hub + offset + kind
            for option in range(rng.randint(1, variants)):
                sku = 4 * fit + option
                brand = rng.randint(1, 20)
                catalog.append((rng.choice((1, 1, 1, 2)), fit, sku, brand))
                # The standard product is stocked. Alternatives may sell out.
                for batch in range(rng.randint(int(option == 0), batches)):
                    lot = 4 * sku + batch
                    packs = rng.randint(1, 12)
                    lots.append((rng.choice((0, 1, 1, 1, 2)), lot, sku, packs))
    rng.shuffle(catalog)
    rng.shuffle(lots)
    return kinds, tuple(catalog), tuple(lots)


def generate(seed, n):
    """Return five immutable tables, their join edges and the station column."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)
    hubs = max(1, n // 64)
    budget = n // hubs
    brakes, pads, pad_lots = _inventory(rng, hubs, budget, 0, 4, 4)
    grades, oils, oil_lots = _inventory(rng, hubs, budget, 4, 3, 3)

    tickets = []
    for i in range(n):
        base = 8 * (i % hubs)
        station = base + rng.randrange(8)
        # The fleet's common bike model uses the standard pair of fittings.
        if rng.randrange(3) == 0:
            brake, grade = 0, 0
        else:
            brake, grade = rng.randrange(brakes), rng.randrange(grades)
        weight = rng.choice((-2, -1, 0, 1, 1, 1, 1, 2))
        tickets.append((weight, station, base + brake, base + 4 + grade))
    rng.shuffle(tickets)

    tables = (tuple(tickets), pads, oils, pad_lots, oil_lots)
    edges = ((0, 2, 1), (0, 3, 1), (1, 2, 2), (2, 2, 2))
    return tables, edges, 1
