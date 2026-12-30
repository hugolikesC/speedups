import random


TITLE = "Campground boat rental pickup queue"
DESCRIPTION = (
    "The campground boathouse fills a rack of twelve rental slips with the "
    "earliest scheduled pickups. Within each pickup slot, orders for more "
    "boats come first and equal sizes keep their booking order."
)


def make(n, seed):
    rng = random.Random(seed)
    days = max(1, (n + 47) // 48)
    rows = []
    for ticket in range(1, n + 1):
        # Hours from the first midnight of the booking calendar.
        day = rng.randrange(days)
        pickup = 24 * day + rng.choice((8, 9, 9, 10, 11, 13, 14, 14, 15, 16))
        boats = rng.choice((1, 1, 1, 2, 2, 3, 4))
        craft = rng.choice(("canoe", "single kayak", "tandem kayak", "rowboat"))
        rows.append((pickup, boats, craft, f"BR{ticket:05d}"))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return min(n, 12)
