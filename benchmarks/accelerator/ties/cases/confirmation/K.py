import random


TITLE = "Bakery oven tickets and pickup slots"
DESCRIPTION = (
    "Bake orders arrive nearly in oven ticket order, with orders sharing a "
    "ticket ranked by pickup time in minutes after midnight."
)


def make(n, seed):
    rng = random.Random(seed)
    first = rng.randrange(100000, 900000)
    shared = n // 25
    tickets = n - shared
    rows = []
    for i in range(tickets):
        ticket = f"B{first + i:06d}"
        product = rng.choice(("baguette", "rye loaf", "oat rolls", "ciabatta"))
        # Choose which remaining oven loads will supply two orders.
        split = rng.randrange(tickets - i) < shared
        if split:
            shared -= 1
        for _ in range(2 if split else 1):
            pickup = rng.choice((420, 480, 540, 630, 720))
            quantity = rng.randrange(1, 25)
            rows.append((ticket, pickup, product, quantity, len(rows) + 1))

    for _ in range(n // 32):
        j = rng.randrange(n - 1)
        rows[j], rows[j + 1] = rows[j + 1], rows[j]
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
