import random


TITLE = "Next six cans for the hardware shop paint shakers"
DESCRIPTION = (
    "The paint counter displays up to six cans by earliest promised pickup "
    "window, then by shortest estimated shaker cycle. Ties retain check-in order."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    ticket = 0
    while len(rows) < n:
        ticket += 1
        pickup_minutes = 15 * rng.randint(1, 8)
        cycle_seconds = rng.choice((60, 90, 120, 180))
        tint = f"T{rng.randrange(10000):04d}"
        # A ticket can cover several cans of the same tint and size.
        count = min(n - len(rows), rng.choice((1, 1, 1, 2, 2, 3, 4)))
        for can in range(1, count + 1):
            rows.append((pickup_minutes, cycle_seconds, ticket, can, tint))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 6)
