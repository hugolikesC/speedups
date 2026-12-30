import random


TITLE = "Public garden path sign print runs"
DESCRIPTION = (
    "Most garden path signs are green, and the print shop sorts shuffled panels "
    "by colour and then post number while keeping paired directions in their submitted order."
)

_COLOURS = ("Green", "Blue", "Ochre", "White")
_DESTINATIONS = (
    "Main gate", "Fountain", "Stone bridge", "East terrace", "Pavilion",
    "Courtyard", "Cafe", "North arch", "Lake walk", "Visitor centre",
)


def make(n, seed):
    rng = random.Random(seed)
    post = rng.randrange(100, 900)
    rows = []
    while len(rows) < n:
        colour = rng.choices(_COLOURS, weights=(78, 16, 5, 1))[0]
        count = 2 if n - len(rows) >= 2 and rng.randrange(8) == 0 else 1
        for place in rng.sample(_DESTINATIONS, count):
            rows.append((colour, post, place, rng.choice(("Left", "Ahead", "Right"))))
        post += 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
