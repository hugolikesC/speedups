import random


TITLE = "Courier waypoints by arrival window"
DESCRIPTION = (
    "A nearly chronological courier manifest pairs stops in quarter-hour arrival "
    "windows and ranks them by window start, then by ascending service code, "
    "keeping manifest order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    first_ticket = rng.randrange(100000, 990000)
    tickets = list(range(first_ticket, first_ticket + n))
    rng.shuffle(tickets)
    first_slot = rng.randrange(48)
    rows = []
    for i, ticket in enumerate(tickets):
        # Minutes from midnight on day zero, with 48 windows per dispatch day.
        day, slot = divmod(first_slot + i // 2, 48)
        window = day * 1440 + 8 * 60 + 15 * slot
        rows.append((window, rng.randrange(3), ticket))

    # A few neighboring stops from consecutive windows arrive out of order.
    boundaries = range(2, n, 2)
    for j in rng.sample(boundaries, (len(boundaries) + 23) // 24):
        rows[j - 1], rows[j] = rows[j], rows[j - 1]
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
