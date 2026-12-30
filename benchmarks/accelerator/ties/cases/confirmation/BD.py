import json
import random


TITLE = "Aquarium display cards by tank and rotation slot"
DESCRIPTION = (
    "Cards arrive in descending tank order and sort by ascending tank number "
    "then by the rotation slot in their JSON playback settings, preserving "
    "export order within each slot."
)


def make(n, seed):
    rng = random.Random(seed)
    assets = list(range(1, n + 1))
    rng.shuffle(assets)
    rows = []
    tank = 1
    while assets:
        left = len(assets)
        # Reserve at least 16 cards for the next tank if another is needed.
        count = left if left <= 64 else rng.randint(16, min(64, left - 16))
        for _ in range(count):
            playback = json.dumps({
                "slot": rng.randint(1, 12),
                "seconds": rng.choice((10, 15, 20)),
                "template": rng.choice(("photo", "diagram", "map")),
            })
            rows.append((tank, assets.pop(), playback))
        tank += 1
    return tuple(reversed(rows))


def primary(row):
    return row[0]


def secondary(row):
    return json.loads(row[2])["slot"]


def limit(n):
    return None
