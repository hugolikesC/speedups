import random


TITLE = "Weekly inspections of street tree planting sites"
DESCRIPTION = (
    "A crew shortlists up to 25 planting sites for the week, starting with "
    "blocks that have the least tree canopy cover. For equal canopy percentages, "
    "higher weekday foot traffic comes first, with ties kept in survey order."
)


def make(n, seed):
    rng = random.Random(seed)
    block = rng.randrange(1000, 9000)
    sites = []
    while len(sites) < n:
        canopy_percent = rng.randint(0, 45)
        # Nearby sites share a block estimate, rounded to 25 pedestrians a day.
        baseline = rng.randint(3, 60) * 25
        count = min(rng.randint(1, 6), n - len(sites))
        for position in range(1, count + 1):
            foot_traffic = baseline + 25 * rng.randint(-2, 2)
            site_code = f"B{block:05d}-{position}"
            surface = rng.choice(("grass verge", "paved strip", "empty tree pit"))
            sites.append((canopy_percent, foot_traffic, site_code, surface))
        block += 1
    return tuple(sites)


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return min(n, 25)
