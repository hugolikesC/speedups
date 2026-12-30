import random


TITLE = "Low lake levels during seasonal drawdown"
DESCRIPTION = (
    "Shuffled half-hourly lake readings are ranked from lowest to highest in "
    "millimetres above gauge zero, with earlier readings first on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    if not n:
        return ()

    level = rng.randint(16000, 18000)
    pauses = n // 16
    drops = [0] * pauses + [rng.randint(1, 2) for _ in range(n - 1 - pauses)]
    rng.shuffle(drops)

    rows = [(0, level)]
    for interval, drop in enumerate(drops, 1):
        level -= drop
        rows.append((interval * 30, level))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return row[0]


def limit(n):
    return max(1, n // 100)
