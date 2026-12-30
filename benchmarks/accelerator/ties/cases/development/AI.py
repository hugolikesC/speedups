from random import Random


TITLE = "Craft shop pick list by order number and aisle"
DESCRIPTION = (
    "A craft shop exports order lines newest first, mostly one per order, "
    "and prints them by increasing order number and then by stock aisle."
)


def make(n, seed):
    rng = Random(seed)
    order = rng.randrange(20000, 90000)
    rows = []
    for start in range(0, n, 16):
        # One order in each full block has a second, different product.
        second = rng.randrange(1, 16)
        for offset in range(min(16, n - start)):
            if offset == second:
                product = (product + rng.randrange(1, 160)) % 160
            else:
                order -= 1
                product = rng.randrange(160)
            aisle = "ABCDEFGH"[product // 20]
            rows.append((order, aisle, f"SKU-{product + 1:03d}", rng.randint(1, 4)))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
