from random import Random

TITLE = "Used camera rotation for an eight-stand shop window"
DESCRIPTION = (
    "Fill up to eight window stands with used cameras that have waited longest "
    "in the display queue. Earlier entry weeks come first, then cosmetic grades "
    "from A to C, with shelf order breaking ties."
)


def make(n, seed):
    rng = Random(seed)
    first_tag = rng.randrange(10000, 90000)
    styles = ("compact", "SLR", "rangefinder", "mirrorless", "instant")
    cameras = []
    for i in range(n):
        # Recent arrivals are more common in this half-year rotation.
        week = max(rng.randint(1, 26), rng.randint(1, 26))
        grade = rng.choice(("A", "B", "B", "B", "C"))
        cameras.append((first_tag + i, rng.choice(styles), week, grade))
    rng.shuffle(cameras)
    return tuple(cameras)


def primary(row):
    return row[2]


def secondary(row):
    return row[3]


def limit(n):
    return min(n, 8)
