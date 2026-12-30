import random


TITLE = "Theatre programme trolley dispatch"
DESCRIPTION = (
    "Each trolley takes up to twelve programme bundles by curtain time and then "
    "by foyer stop number. Bundles for the same performance and stop keep their "
    "packing order."
)


def make(n, seed):
    rng = random.Random(seed)
    route = ("Box office", "Stalls foyer", "Circle bar", "Balcony kiosk")
    rows = []
    day = 0
    while len(rows) < n:
        batch = []
        for hour in (14, 19):
            # Curtain time in minutes from the start of the run.
            curtain = day * 1440 + hour * 60 + 30
            for stop, desk in enumerate(route, 1):
                for pack in range(rng.randint(1, 5)):
                    large = pack == 0 and rng.randrange(5) == 0
                    edition = "Large print" if large else "Standard"
                    label = f"P{day:04d}-{len(batch) + 1:02d}"
                    batch.append((curtain, stop, desk, edition, label))
        # The print room packs both performances together each day.
        rng.shuffle(batch)
        rows.extend(batch[:n - len(rows)])
        day += 1
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 12)
