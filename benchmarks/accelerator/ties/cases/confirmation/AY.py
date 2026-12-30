import random


TITLE = "Bowling season leader with a playoff tiebreak"
DESCRIPTION = (
    "Shuffled entries rank by season pinfall capped at 12000, then by the sum "
    "of the best three of four playoff games, both highest first with exact "
    "ties kept in input order."
)


def make(n, seed):
    rng = random.Random(seed)
    capped = (3 * n + 4) // 5
    totals = rng.sample(range(7200, 12000), n - capped)
    totals.extend(rng.randint(12000, 16560) for _ in range(capped))
    entries = rng.sample(range(10000, 100000), n)
    rows = []
    for entry, pins in zip(entries, totals):
        # The league posts capped points after a 72-game season.
        average = pins // 72
        games = tuple(rng.randint(average - 35, average + 35) for _ in range(4))
        rows.append((entry, min(pins, 12000), games))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return -row[1]


def secondary(row):
    games = row[2]
    return min(games) - sum(games)


def limit(n):
    return 1
