from random import Random


TITLE = "Sports equipment loans awaiting return"
DESCRIPTION = (
    "The equipment desk lists up to 20 open loans by earliest due date, "
    "putting the largest number of items still out first on each date. "
    "Loans tied on both measures keep their register order."
)


def make(n, seed):
    rng = Random(seed)
    gear = (
        ("training bib", 24),
        ("tennis racket", 8),
        ("football", 6),
        ("relay baton", 4),
        ("marker cone", 30),
        ("hockey stick", 16),
    )
    rows = []
    for ticket in range(1, n + 1):
        item, maximum = rng.choice(gear)
        issued = rng.randint(1, maximum)
        returned = rng.randrange(issued) if rng.randrange(4) == 0 else 0
        due = f"2027-04-{rng.randint(1, 30):02d}"
        rows.append((due, issued, returned, item, f"EQ-{ticket:05d}"))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[2] - row[1]


def limit(n):
    return min(n, 20)
