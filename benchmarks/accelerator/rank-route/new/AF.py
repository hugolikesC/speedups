import random


TITLE = "New zines for a library quick-read display"
DESCRIPTION = (
    "A library fills twelve display pockets with the most recently acquired zines, "
    "ordering by weeks since arrival and then by page count so shorter reads lead "
    "within each weekly batch. Exact ties keep shelf order."
)


def make(n, seed):
    rng = random.Random(seed)
    first = ("Paper", "Midnight", "River", "Quiet", "Pocket", "City", "Cloud", "Neon")
    last = ("Atlas", "Echoes", "Sketches", "Garden", "Windows", "Notes", "Lines", "Ink")
    rows = []
    for i in range(n):
        drawer, slot = divmod(i, 32)
        locator = f"Z{drawer + 1:03d}-{slot + 1:02d}"
        title = f"{rng.choice(first)} {rng.choice(last)} No. {rng.randint(1, 60)}"
        weeks_since_arrival = rng.randrange(156)
        pages = 4 * rng.choice((2, 3, 4, 4, 5, 6, 6, 8, 8, 10, 12, 16))
        rows.append((locator, title, weeks_since_arrival, pages))
    return tuple(rows)


def primary(row):
    return row[2]


def secondary(row):
    return row[3]


def limit(n):
    return min(n, 12)
