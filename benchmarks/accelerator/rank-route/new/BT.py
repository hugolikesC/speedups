import random


TITLE = "Practice bay allocation at a climbing club"
DESCRIPTION = (
    "The club assigns six practice bays for its next session, one per group. "
    "Groups with fewer bookings in the previous four weeks go first, then those "
    "that applied earlier in the signup window, with roster order breaking ties."
)


def make(n, seed):
    rng = random.Random(seed)
    drills = ("Footwork", "Balance", "Route reading", "Traverses", "Pacing")
    requests = []
    for number in range(1, n + 1):
        bookings = rng.choice((0, 0, 1, 1, 1, 2, 2, 3, 4))
        minute = rng.randrange(90)
        group = f"G{number:04d}"
        requests.append((bookings, minute, group, rng.choice(drills)))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(6, n)
