import json
import random


TITLE = "Observatory images by night and star width"
DESCRIPTION = (
    "The observatory browser groups the latest images and archive references by "
    "night, newest first, then sorts each group by increasing star width from "
    "the JSON quality reports."
)


def make(n, seed):
    rng = random.Random(seed)
    latest = (3 * n + 4) // 5
    nights_back = 0
    rows = []
    for i in range(n):
        # Keep a second reference frame for every seventh archive night.
        if i >= latest and (i - latest + 1) % 8:
            nights_back += rng.randint(1, 3)
        report = json.dumps({
            "filter": rng.choice(("g", "r", "i", "z")),
            "star_width_mas": rng.randrange(650, 3001, 25),
        })
        rows.append((nights_back, f"frame-{i + 1:05d}.fits", report))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return json.loads(row[2])["star_width_mas"]


def limit(n):
    return min(20, n)
