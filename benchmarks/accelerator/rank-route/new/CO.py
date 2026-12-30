import random


TITLE = "Community garden watering shortlist by bed moisture"
DESCRIPTION = (
    "A volunteer can water up to eight beds per round. Choose the lowest soil "
    "moisture readings first, breaking ties by longest wait since watering "
    "and then by walking order."
)


def make(n, seed):
    rng = random.Random(seed)
    beds = []
    for i in range(n):
        # The garden runs morning and evening rounds along the same path.
        hours_since = 12 * rng.randint(1, 7)
        moisture_pct = rng.randint(30, 47) - hours_since // 4
        bed = f"Bed {i + 1:04d}"
        tap = f"Tap {i // 16 + 1:03d}"
        beds.append((bed, moisture_pct, hours_since, tap))
    return tuple(beds)


def primary(row):
    return row[1]


def secondary(row):
    return -row[2]


def limit(n):
    return min(n, 8)
