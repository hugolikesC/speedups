import random

TITLE = "Trainset maintenance cards by scheduled start"
DESCRIPTION = "Order coach maintenance cards by trainset number and then by scheduled start minute, keeping intake order for parallel work in the two bays."

_JOBS = ("seat repairs", "paint touchup", "floor trim", "window seals")


def make(n, seed):
    rng = random.Random(seed)
    first_set = rng.randrange(1000, 7000)
    cards = []
    for offset in range(0, n, 4):
        trainset = first_set + offset // 4
        start = rng.choice((420, 450, 480, 510))
        for i in range(min(4, n - offset)):
            # Each pair of coaches occupies both bays for two hours.
            minute = start + 120 * (i // 2)
            bay = 1 + i % 2
            cards.append((trainset, minute, i + 1, bay, rng.choice(_JOBS)))
    rng.shuffle(cards)
    return tuple(cards)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
