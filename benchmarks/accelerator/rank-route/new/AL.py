import random


TITLE = "Front table selections at an independent bookstore"
DESCRIPTION = (
    "The shop has two display tables with room for nine titles each. "
    "Rank in-stock books by most copies sold over the last four weeks, "
    "breaking ties in favor of titles with fewer weeks on the shelf."
)


def make(n, seed):
    rng = random.Random(seed)
    first_code = rng.randrange(10000, 90000)
    sections = ("Fiction", "History", "Art", "Essays", "Travel", "Poetry")
    regular = (0,) * 20 + (1, 1, 2)
    popular = (0, 1, 1, 2, 2, 3, 4)
    rows = []
    for i in range(n):
        weeks = rng.randint(1, 104)
        demand = popular if rng.randrange(25) == 0 else regular
        # Most recent week first, with zero sales before the book arrived.
        sales = tuple(rng.choice(demand) if j < weeks else 0 for j in range(4))
        rows.append((f"B{first_code + i:05d}", weeks, sales, rng.choice(sections)))
    return tuple(rows)


def primary(row):
    return -sum(row[2])


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 18)
