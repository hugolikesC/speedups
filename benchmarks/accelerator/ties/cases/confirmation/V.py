import random


TITLE = "Embroidery kit offers for a craft marketplace feature"
DESCRIPTION = (
    "A craft marketplace features one embroidery kit offer by ascending "
    "design code, then by the lowest combined price and postage from a "
    "pipe-delimited quote in cents."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for first in range(0, n, 2):
        # Two sellers can list the same design in the curated feature queue.
        code = f"F{first // 2 + 1:04d}"
        base = rng.randrange(12, 46) * 100
        for index in range(first, min(first + 2, n)):
            price = base + rng.randrange(5) * 50
            postage = rng.randrange(4, 9) * 50
            rows.append((code, index + 1, f"{price}|{postage}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    price, postage = row[2].split("|")
    return int(price) + int(postage)


def limit(n):
    return 1
