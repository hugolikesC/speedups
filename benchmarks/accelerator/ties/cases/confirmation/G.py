import random


TITLE = "Album contact sheet by photo session"
DESCRIPTION = (
    "An album contact sheet lists up to 64 photo picks by session code and then "
    "by seconds since midnight, keeping import order for tied burst shots."
)


def make(n, seed):
    rng = random.Random(seed)
    first = rng.randrange(100_000, 900_000)
    sessions = n - n // 20
    rows = []
    for i in range(n):
        if i < sessions:
            code = f"PS-{first + i:06d}"
            second = rng.randrange(8 * 3600, 20 * 3600)
        else:
            # Another pick from a short burst in an existing session.
            code, second, _ = rows[rng.randrange(sessions)]
            second += rng.randrange(3)
        rows.append((code, second, f"IMG_{i + 1:04d}.jpg"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 64)
