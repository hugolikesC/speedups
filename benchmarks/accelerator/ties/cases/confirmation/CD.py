import random


TITLE = "Cartoon shot review queue"
DESCRIPTION = "A cartoon editor reviews up to 64 shuffled records by scene number and then by zero-padded shot code, keeping alternate takes in import order."


def make(n, seed):
    rng = random.Random(seed)
    scenes = (n + 3) // 4
    counts = [1] * scenes
    for _ in range(n - scenes):
        counts[rng.randrange(scenes)] += 1

    rows = []
    for scene, count in enumerate(counts, 1):
        shot = 0
        for _ in range(count):
            if shot and rng.randrange(4) == 0:
                take += 1
            else:
                shot += 10
                take = 1
            frames = rng.randint(12, 240)
            rows.append((scene, f"SH{shot:05d}", take, frames))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 64)
