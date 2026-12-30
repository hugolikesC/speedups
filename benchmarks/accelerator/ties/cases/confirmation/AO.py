import random


TITLE = "Solar panel readings by site and panel tag"
DESCRIPTION = (
    "A fleet report sorts timestamped solar panel readings in watts by site number, "
    "then by panel tag after trimming spaces, folding case and treating underscores as hyphens."
)


def make(n, seed):
    rng = random.Random(seed)
    first_site = rng.randrange(100000, 900000)
    tags = (" PV_A1", "pv-a1 ", "PV_B1 ", " pv-b1", "PV-C1", "pv_c1 ")
    rows = []
    for i in range(n):
        # Some sites send another reading in the same upload.
        site = rng.choice(rows)[0] if i % 16 == 15 else first_site + i
        tag = rng.choice(tags)
        minute = rng.randrange(7 * 60, 18 * 60)
        watts = rng.randrange(451)
        rows.append((site, tag, minute, watts))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1].strip().casefold().replace("_", "-")


def limit(n):
    return None
