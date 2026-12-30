import random


TITLE = "Walking path sign panels by post and destination"
DESCRIPTION = (
    "A shuffled inventory of left and right arrows on walking path posts is "
    "ordered by post number, then by destination with case folded and spaces collapsed."
)

_DESTINATIONS = (
    "Pine  Gate", "winter pond", "MILL   LANE", " Mill Lane ",
    "Birch Hollow", "BEACON  HILL", " Beacon hill", "fern  brook",
    "South Meadow", " RIDGE  VIEW ", "Oak Steps", "Stone  Arch",
)


def make(n, seed):
    rng = random.Random(seed)
    # Each panel records the post, printed destination, arrow and distance in metres.
    panels = [
        (1 + i // 2, rng.choice(_DESTINATIONS), ("left", "right")[i % 2],
         rng.randrange(50, 3050, 50))
        for i in range(n)
    ]
    rng.shuffle(panels)
    return tuple(panels)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return None
