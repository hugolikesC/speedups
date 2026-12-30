import random


TITLE = "Wash rack priority for reusable shipping crates"
DESCRIPTION = (
    "At noon a depot fills a 24-place wash rack with returned crates booked "
    "for the earliest departures that day. Within each departure, earlier "
    "arrivals come first and crates checked in together keep their staging order."
)


def make(n, seed):
    rng = random.Random(seed)
    departures = ("12:45", "13:30", "14:45", "16:00", "17:30", "19:00", "21:00")
    rows = []
    remaining = 0
    for tag in rng.sample(range(100000, 1000000), n):
        if remaining == 0:
            # All crates on a return cart share its morning check-in scan.
            remaining = rng.randint(4, 12)
            minute = rng.randrange(6 * 60, 12 * 60)
            received = f"{minute // 60:02d}:{minute % 60:02d}"
        rows.append((f"RC-{tag}", rng.choice(departures), received))
        remaining -= 1
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 24)
