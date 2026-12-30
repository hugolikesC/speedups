import random


TITLE = "Upholstery workshop repairs by ticket and urgency"
DESCRIPTION = (
    "Shuffled repair requests are sorted by ticket number and then by urgency "
    "rank, with lower ranks first when a piece of furniture needs two repairs."
)

_PIECES = ("armchair", "sofa", "footstool", "bench")
_FAULTS = ("torn seam", "worn fabric", "loose button", "frayed piping", "flat cushion")


def make(n, seed):
    rng = random.Random(seed)
    extra = n // 25
    first = rng.randrange(10000, 80000)
    rows = [
        (first + i, rng.randint(1, 3), rng.choice(_PIECES), rng.choice(_FAULTS))
        for i in range(n - extra)
    ]
    for ticket, _, piece, fault in rng.sample(rows, extra):
        other = rng.choice(tuple(f for f in _FAULTS if f != fault))
        rows.append((ticket, rng.randint(1, 3), piece, other))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
