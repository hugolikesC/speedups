import random


TITLE = "Loading the projection cart at an independent cinema"
DESCRIPTION = (
    "A single-screen cinema has eight spaces on its projection cart. "
    "Staff take reels in order of screening start time, then reel number "
    "within each print."
)


def make(n, seed):
    rng = random.Random(seed)
    schedule = []
    show = 0
    while len(schedule) < n:
        day, slot = divmod(show, 3)
        # Three shows a day, in minutes since midnight on the first day.
        start = 1440 * day + 60 * (14 + 3 * slot) + rng.choice((0, 10, 15))
        count = min(rng.randint(4, 7), n - len(schedule))
        schedule.extend((start, reel) for reel in range(1, count + 1))
        show += 1

    # Can tags follow intake order, independent of projection order.
    rng.shuffle(schedule)
    first_tag = rng.randrange(100000, 900000)
    return tuple((start, reel, f"CAN-{tag}")
                 for tag, (start, reel) in enumerate(schedule, first_tag))


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 8)
