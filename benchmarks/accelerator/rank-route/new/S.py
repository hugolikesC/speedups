import random


TITLE = "Community radio catch-up index by programme and air date"
DESCRIPTION = (
    "An editor rebuilds the full catch-up index by programme title, with the "
    "newest broadcast day first under each title. Clips from the same episode "
    "stay in the order they aired."
)


def make(n, seed):
    rng = random.Random(seed)
    # The weekly schedule has a morning and evening slot each day.
    shows = (
        "Corner Kettle", "After the Tram",
        "Garden Gate", "Night Loom",
        "Market Bell", "Side Street Sounds",
        "Tides and Trails", "Porchlight Plays",
        "Common Table", "Friday Foundry",
        "Repair Cafe", "Lantern Jazz",
        "Footpath Tales", "Signal at Dusk",
    )
    slot = rng.randrange(52 * len(shows))
    rows = []
    while len(rows) < n:
        title = shows[slot % len(shows)]
        day = slot // 2 + 1  # Days since the station opened, starting at one.
        minute = rng.randrange(1, 5)
        count = min(rng.randint(1, 5), n - len(rows))
        for part in range(1, count + 1):
            asset = f"cart-{slot:05d}-{part:02d}"
            rows.append((title, day, minute, asset))
            minute += rng.randrange(6, 13)
        slot += 1
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return None
