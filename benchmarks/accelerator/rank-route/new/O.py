import random


TITLE = "Backstage puppet rail by rigging start and entrance"
DESCRIPTION = (
    "The backstage rail holds twelve puppets in order of when rigging must "
    "start. The earlier entrance breaks a tie, then unpacking order decides."
)


def make(n, seed):
    rng = random.Random(seed)
    rigs = (("glove", 15), ("shadow", 30), ("rod", 45),
            ("marionette", 90), ("tandem", 120))
    roles = ("dragon", "fox", "owl", "jester", "giant", "sprite")
    rows = []
    entrance = 0
    remaining = 0
    for i in range(n):
        if not remaining:
            if i:
                entrance += rng.choice((30, 45, 60, 90))
            remaining = rng.randint(1, 5)
        rig, lead = rng.choice(rigs)
        rows.append((f"PT{i + 1:04d}", entrance, lead, rig, rng.choice(roles)))
        remaining -= 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[1] - row[2]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 12)
