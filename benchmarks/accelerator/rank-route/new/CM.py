import random


TITLE = "Arts festival rehearsal room allocation queue"
DESCRIPTION = (
    "The festival desk reviews eight rehearsal requests at a time, starting with "
    "the earliest performances. For the same curtain time, acts with fewer suitable "
    "rooms available come first, with submission order breaking ties."
)


def make(n, seed):
    rng = random.Random(seed)
    studios = (
        ("piano", (0, 4)),
        ("dance floor", (1, 2, 3, 6)),
        ("amplified", (5, 7)),
        ("read-through", (0, 1, 2, 3, 4, 5, 6, 7)),
    )
    requests = []
    for ticket in range(1, n + 1):
        # Minutes since midnight on the first festival day.
        curtain = rng.randrange(10) * 1440 + rng.randrange(720, 1350, 30)
        need, suitable = rng.choice(studios)
        # One bit per studio free during the act's rehearsal window.
        free = rng.sample(suitable, rng.randint(1, len(suitable)))
        rooms = sum(1 << studio for studio in free)
        requests.append((curtain, rooms, need, ticket))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return row[1].bit_count()


def limit(n):
    return min(n, 8)
