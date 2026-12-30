"""Choose returned board games for the next round of piece counts."""

from random import Random


TITLE = "Counting trays for the board game return shelf"
DESCRIPTION = (
    "A lending library fills six counting trays by earliest pickup window, "
    "with unreserved games last. Within each group, fewer pieces listed on "
    "the unchecked bags come first, with ties kept in return shelf order."
)


def make(n, seed):
    rng = Random(seed)
    first_tag = rng.randrange(10000, 90000)
    rows = []
    for i in range(n):
        # Windows 0 through 7 are booked pickups. Code 8 means no booking.
        pickup = rng.randrange(8) if rng.randrange(3) == 0 else 8
        bag_sizes = tuple(rng.randint(1, 24) for _ in range(rng.randint(1, 5)))
        rows.append((pickup, bag_sizes, f"BG-{first_tag + i}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return sum(row[1])


def limit(n):
    return min(n, 6)
