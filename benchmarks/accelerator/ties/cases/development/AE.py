from random import Random


TITLE = "Exhibition display panel installation queue"
DESCRIPTION = (
    "A crew splits the display panels into two loads by installation window "
    "and then printed wall code, keeping check-in order on ties."
)


def make(n, seed):
    rng = Random(seed)
    panels = []
    for number in range(1, n + 1):
        window = rng.randint(1, 6)
        wall = f"{rng.choice('ABCDEFGH')}-{rng.randint(1, 24):02d}"
        panels.append((window, wall, f"DP-{number:04d}"))
    rng.shuffle(panels)
    return tuple(panels)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return max(1, n // 2)
