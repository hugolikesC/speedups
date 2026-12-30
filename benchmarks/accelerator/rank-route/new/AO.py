import random


TITLE = "Community projector loan desk pickup queue"
DESCRIPTION = (
    "The loan desk fills six pickup bays with projector kits in order of collection time. "
    "Within a time slot, kits with more accessories come first, with ties kept in booking order."
)


def make(n, seed):
    rng = random.Random(seed)
    first_ticket = rng.randrange(100000, 900000)
    times = ("10:00", "13:00", "16:00", "18:00")
    extras = ("screen", "stand", "speaker", "adapter", "extension lead")
    rows = []
    for i in range(n):
        day = rng.randint(1, 14)
        slot = f"Day {day:02d} {rng.choice(times)}"
        count = rng.choice((0, 1, 1, 2, 2, 3, 4))
        accessories = tuple(rng.sample(extras, count))
        rows.append((slot, accessories, first_ticket + i))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -len(row[1])


def limit(n):
    return min(n, 6)
