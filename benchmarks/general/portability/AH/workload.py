"""Locate a starting pick bin for each line of a warehouse transfer batch."""

from random import Random


def project(row):
    """Return the item code printed on the bin label."""
    return row[3]


def special(rows, requests):
    """Resolve only requested codes, keeping their first location in pick order."""
    pending = set(requests)
    found = {}
    for index, row in enumerate(rows):
        sku = row[3]
        if sku in pending:
            found[sku] = index
            pending.remove(sku)
            if not pending:
                break
    return tuple(found.get(sku, -1) for sku in requests)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    def shuffled(values):
        items = list(values)
        for i in range(len(items) - 1, 0, -1):
            j = draw(i + 1)
            items[i], items[j] = items[j], items[i]
        return items

    # High-volume items have two pick bins. Physical positions are assigned
    # independently of the order in which the transfer lines arrive.
    catalogue = shuffled(range(100000, 100840))
    stocked = catalogue[:800]
    unavailable = catalogue[800:]
    bins = shuffled(stocked + stocked[:224])
    rows = tuple((1 + i // 64, 1 + (i // 4) % 16, 1 + i % 4, sku, 1 + draw(24))
                 for i, sku in enumerate(bins))

    # Eight stores replenish overlapping selections from a common assortment.
    ordinary = []
    exceptions = shuffled(range(8))[:2]
    for store in range(8):
        order = shuffled(stocked[:16])[:8]
        if store in exceptions:
            order[draw(8)] = unavailable[exceptions.index(store)]
        ordinary.extend(order)

    # A one-off stock relocation uses distinct lines from an older manifest.
    adverse = shuffled(shuffled(stocked)[:56] + unavailable[:8])
    return {"ordinary": (rows, tuple(ordinary)), "adverse": (rows, tuple(adverse))}
