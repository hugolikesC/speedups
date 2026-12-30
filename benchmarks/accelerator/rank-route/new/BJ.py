import random


TITLE = "Frisbee rotation for a twelve-slot loan stand"
DESCRIPTION = (
    "To fill a twelve-slot loan stand, staff choose frisbees with the fewest "
    "display shifts this month, then the fewest lifetime loans. "
    "Ties follow storage bin order."
)


def make(n, seed):
    rng = random.Random(seed)
    colours = ("coral", "blue", "lime", "violet", "white", "gold")
    rows = []
    for number in range(1, n + 1):
        tag = f"F{number:04d}"
        shifts = rng.randrange(8)
        prior_loans = rng.randrange(48)
        month_loans = rng.randint(0, 2 * shifts)
        rows.append((tag, rng.choice(colours), shifts, prior_loans + month_loans))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[2]


def secondary(row):
    return row[3]


def limit(n):
    return min(n, 12)
