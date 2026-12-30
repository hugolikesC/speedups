from random import Random


TITLE = "Library book holds by active waiting time"
DESCRIPTION = (
    "A library exports holds in descending book order and needs them grouped by "
    "ascending book number, with the longest total active wait first and ties "
    "kept in export order."
)


def make(n, seed):
    rng = Random(seed)
    highest_book = rng.randrange(100000, 900000)
    first_ticket = rng.randrange(1000000, 9000000)
    rows = []
    for i in range(n):
        book = highest_book - i // 4
        # Each pause ends an active interval. The current one can start today.
        pauses = rng.choice((0, 0, 0, 1, 1, 2))
        earlier = tuple(rng.randint(1, 14) for _ in range(pauses))
        intervals = earlier + (rng.randrange(21),)
        rows.append((book, first_ticket + i, intervals))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -sum(row[2])


def limit(n):
    return None
