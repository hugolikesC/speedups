from random import Random


TITLE = "Coastal buoy wave heights by tide cycle"
DESCRIPTION = (
    "A feed combines many wave reports from the current tide with one sample "
    "per earlier tide and orders them by tide number, then buoy number, "
    "preserving arrival order on ties."
)


def make(n, seed):
    rng = Random(seed)
    current = rng.randrange(12000, 16000)
    archived = 3 * n // 8
    rows = []
    for i in range(n):
        tide = current - i - 1 if i < archived else current
        buoy = rng.randint(1, 24)
        elapsed_seconds = rng.randrange(43200)
        wave_height_cm = rng.randint(20, 220)
        rows.append((tide, buoy, elapsed_seconds, wave_height_cm))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
