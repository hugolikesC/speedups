import random

TITLE = "Soap batches for the wrapping cart"
DESCRIPTION = (
    "Load one soap batch per tray on a twelve-tray wrapping cart for local shop orders. "
    "Take the earliest pickup days first and sort each day by scent to group batches that use the same label roll."
)


def make(n, seed):
    rng = random.Random(seed)
    scents = ("Bergamot", "Cedar", "Lavender", "Mint", "Rose", "Sandalwood", "Unscented")
    orders = []
    ticket = rng.randrange(10000, 80000)
    while len(orders) < n:
        shop = rng.randrange(1, 31)
        pickup_day = rng.randrange(1, 15)
        # One order can request several scents for the same pickup.
        requested = rng.sample(scents, rng.randint(1, 4))
        for scent in requested[:n - len(orders)]:
            bars = 12 * rng.randint(1, 5)
            orders.append((pickup_day, scent, ticket, shop, bars))
        ticket += 1
    return tuple(orders)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 12)
