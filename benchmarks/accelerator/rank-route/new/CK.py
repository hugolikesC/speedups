import random


TITLE = "Campsite cooking kits for the packing queue"
DESCRIPTION = (
    "The rental desk packs up to twelve kits in pickup order, starting with the "
    "most pieces at each pickup time. Each camper gets a bowl, mug and spoon, "
    "and the kit includes pots with separate lids and optional frying pans."
)


def make(n, seed):
    rng = random.Random(seed)
    kits = []
    for serial in range(1, n + 1):
        slot = rng.randrange(17)
        pickup = f"{8 + slot // 2:02d}:{30 * (slot % 2):02d}"
        campers = rng.choice((1, 2, 2, 3, 4, 4, 6, 8))
        sets = (campers + 3) // 4
        pots = sets + rng.randrange(2)
        pans = rng.randrange(sets + 1)
        kits.append((pickup, campers, pots, pans, f"KIT-{serial:05d}"))
    rng.shuffle(kits)
    return tuple(kits)


def primary(row):
    return row[0]


def secondary(row):
    return -(3 * row[1] + 2 * row[2] + row[3])


def limit(n):
    return min(n, 12)
