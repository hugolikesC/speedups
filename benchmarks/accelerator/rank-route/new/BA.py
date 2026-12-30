import random


TITLE = "Travelling circus scenery wagon loading order"
DESCRIPTION = (
    "A travelling circus prints the full scenery manifest by ascending wagon code. "
    "Each wagon takes later setup phases first so the earliest pieces unload first, "
    "with scan order preserved within a phase."
)


def make(n, seed):
    rng = random.Random(seed)
    wagons = max(3, (n + 239) // 240)
    tags = list(range(10000, 10000 + n))
    rng.shuffle(tags)
    rows = []
    while tags:
        # The crew scans adjoining pieces of one painted set together.
        wagon = f"W{rng.randint(1, wagons):02d}"
        phase = rng.randint(1, 6)
        motif = rng.choice(("comet", "sunburst", "harlequin", "crescent", "ribbon"))
        pieces = min(len(tags), rng.randint(1, 6))
        for _ in range(pieces):
            rows.append((wagon, phase, motif, tags.pop()))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return None
