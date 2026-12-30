from random import Random


TITLE = "Orchard deliveries by crate size and arrival slot"
DESCRIPTION = (
    "A packing shed sorts a shuffled delivery manifest by increasing crate capacity "
    "in kilograms, then by scheduled arrival time, preserving manifest order on ties."
)
_CRATE_KG = (2, 5, 8, 10, 15, 20)


def make(n, seed):
    rng = Random(seed)
    # Ticket number, kg per crate, arrival minute after midnight, crate count.
    rows = [
        (ticket, rng.choice(_CRATE_KG), 360 + 15 * rng.randrange(48), rng.randint(1, 40))
        for ticket in range(1, n + 1)
    ]
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return None
