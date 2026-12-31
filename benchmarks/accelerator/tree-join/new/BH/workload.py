"""Receiving alternatives for storage pools in a regional warehouse network."""

from random import Random


def _pools(rng, classes, sites):
    pool = 0
    for family in range(classes):
        coverage = min(sites, rng.choice((1, 2, 2, 2, 3, 3, 4)))
        for site in rng.sample(range(sites), coverage):
            yield int(rng.randrange(24) != 0), site, family, pool
            pool += 1


def _catalogue(rng, classes, item_count):
    # Each supplier has up to twelve products and a preferred storage class.
    for sku in range(item_count):
        supplier = sku // 12
        family = supplier % classes if rng.randrange(3) == 0 else rng.randrange(classes)
        yield rng.choice((1, 1, 1, 2)), sku, supplier, family


def _receipts(rng, item_count, n):
    remaining = n
    ticket = 0
    while remaining:
        # Select a supplier in proportion to catalogue size. A ticket lists
        # each delivered product once. Negative lines correct earlier receipts.
        first = (rng.randrange(item_count) // 12) * 12
        stop = min(first + 12, item_count)
        length = min(remaining, stop - first, rng.randrange(1, 9))
        weekday = rng.randrange(5)
        for sku in rng.sample(range(first, stop), length):
            status = rng.randrange(100)
            if status < 3:
                cartons = rng.choice((-1, -1, -2))
            elif status < 5:
                cartons = 0
            else:
                cartons = rng.choice((1, 1, 1, 2, 2))
            yield cartons, ticket, sku, weekday
        ticket += 1
        remaining -= length


def generate(seed, n):
    """Build the receiving ledger and associated storage and handling tables."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer between 1 and 8192")
    rng = Random(seed)
    classes = min(18, max(1, n // 24))
    sites = min(12, (n + 127) // 128)
    item_count = max(1, n // 4)

    pools = tuple(_pools(rng, classes, sites))
    catalogue = tuple(_catalogue(rng, classes, item_count))
    receipts = tuple(_receipts(rng, item_count, n))
    # Every method listed in a pool can serve every listed bay in that pool.
    methods = tuple(
        (int(rng.randrange(12) != 0), method, pool, rng.choice((1, 1, 2)))
        for _, _, _, pool in pools
        for method in rng.sample(range(3), min(n, rng.choice((1, 1, 2, 2, 2, 3))))
    )
    bays = tuple(
        (int(rng.randrange(4) != 0), pool, bay, rng.randrange(1, 5))
        for _, _, _, pool in pools
        for bay in range(min(n, rng.randrange(2, 6)))
    )
    tables = pools, catalogue, receipts, methods, bays
    edges = (
        (0, 2, 3),  # pool and product share a storage class
        (1, 1, 2),  # SKU on a receipt
        (0, 3, 2),  # permitted handling method
        (0, 3, 1),  # compatible bay
    )
    return tables, edges, 1
