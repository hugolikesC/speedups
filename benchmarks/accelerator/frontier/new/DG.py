import random


TITLE = "Walking club picnic waypoints by detour and seating"
DESCRIPTION = (
    "A walking club shortlists up to six picnic stops to scout along its routes. "
    "Shorter round-trip detours in minutes come first, then places with more "
    "seats, with nomination order breaking any remaining ties."
)


def make(n, seed):
    rng = random.Random(seed)
    landmarks = (
        "beside the stone footbridge", "under the twin pines",
        "above the reed beds", "inside the orchard gate",
        "behind the old mill", "at the bend in the towpath",
    )
    nominations = []
    for i in range(n):
        minutes = 2 * rng.randrange(16)
        tables = rng.choice((1, 1, 2, 2, 3, 4))
        seats = tables * rng.choice((4, 6, 8))
        nominations.append((minutes, seats, f"WP-{i + 1:04d}", rng.choice(landmarks)))
    return tuple(nominations)


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return min(n, 6)
