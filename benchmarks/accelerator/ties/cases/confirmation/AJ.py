import random

TITLE = "Museum ceramics stocktake by accession and shelf"
DESCRIPTION = "Shuffled ceramic pieces sort by accession code and then shelf number, with paired pieces sharing an accession and sometimes a shelf."


def make(n, seed):
    rng = random.Random(seed)
    first_year = rng.randrange(1975, 2001)
    count = n - n // 16
    paired = set(rng.sample(range(count), n // 16))
    rows = []
    for index in range(count):
        year, serial = divmod(index, 500)
        code = f"{first_year + year}.{serial + 1:04d}"
        shelf = rng.randrange(1, 120)
        if index in paired:
            vessel, companion = rng.choice((("cup", "saucer"), ("jar", "lid"), ("ewer", "basin")))
            rows.append((code, shelf, vessel))
            rows.append((code, shelf + rng.randrange(2), companion))
        else:
            rows.append((code, shelf, rng.choice(("vase", "plate", "bowl", "jug"))))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 64)
