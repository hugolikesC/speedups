import random


TITLE = "Music practice takes by session and missed beats"
DESCRIPTION = "A music practice journal lists paired takes by ascending session code, then by fewest missed beats, preserving import order on ties."


def make(n, seed):
    rng = random.Random(seed)
    first = rng.randrange(10000, 90000)
    drills = ("scales", "arpeggios", "syncopation", "sight reading", "articulation")
    rows = []
    for i in range(0, n, 2):
        session = f"P{first + i // 2:05d}"
        drill = rng.choice(drills)
        bpm = rng.randrange(60, 145, 5)
        missed = rng.randrange(6)
        rows.append((session, drill, bpm, 1, missed))
        if i + 1 < n:
            retry = max(0, missed + rng.choice((-1, 0, 1)))
            rows.append((session, drill, bpm, 2, retry))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[4]


def limit(n):
    return min(20, n)
