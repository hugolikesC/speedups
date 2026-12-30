import random


TITLE = "Regatta oar bundles for the staging racks"
DESCRIPTION = (
    "Fill eight staging racks by earliest boat pickup slot, starting with the "
    "largest oar bundles in each slot. Count two oars per sculling seat and "
    "one per sweep seat, keeping request order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    rigs = (("sculling", 1), ("sculling", 2), ("sculling", 4),
            ("sweep", 2), ("sweep", 4), ("sweep", 8))
    requests = []
    for number in range(1, n + 1):
        pickup_slot = rng.randint(1, 60)
        rig, seats = rng.choice(rigs)
        requests.append((pickup_slot, rig, seats, f"Boat-{number:04d}"))
    rng.shuffle(requests)
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return -row[2] * (2 if row[1] == "sculling" else 1)


def limit(n):
    return min(n, 8)
