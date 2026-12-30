import random


TITLE = "Brass band rehearsal case issue queue"
DESCRIPTION = (
    "The issue desk lists the next six instrument cases by section call time "
    "and then by storage bay, keeping request order for ties."
)


def make(n, seed):
    rng = random.Random(seed)
    session = rng.randrange(100, 1000)
    # Each section uses two neighboring storage bays.
    sections = (
        ("cornet", "18:20", 1),
        ("flugelhorn", "18:20", 3),
        ("tenor horn", "18:10", 3),
        ("baritone horn", "18:10", 5),
        ("euphonium", "18:10", 5),
        ("trombone", "18:00", 7),
        ("tuba", "18:00", 9),
    )
    requests = rng.choices(sections, weights=(9, 1, 3, 2, 2, 3, 4), k=n)
    return tuple(
        (instrument, call, bay + rng.randrange(2), f"R{session}-{i:04d}")
        for i, (instrument, call, bay) in enumerate(requests, 1)
    )


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return min(6, n)
