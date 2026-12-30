import random

TITLE = "Weekly glasshouse rotation by bloom and display history"
DESCRIPTION = (
    "Curators choose up to twelve plants that can stay in bloom for the full "
    "week, starting with those expected to fade soonest. Ties favor fewer "
    "displays in the past year, then nursery bench order."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        bench, slot = divmod(i, 16)
        if slot == 0:
            # Each bench holds one variety with a shared expected bloom span.
            bloom_days = rng.choice((10, 14, 18, 21, 28, 35))
        days_open = rng.randint(0, bloom_days - 7)
        past_displays = rng.choice((0, 0, 1, 1, 2, 3))
        location = f"B{bench + 1:03d}-{slot + 1:02d}"
        rows.append((bloom_days, days_open, past_displays, location))
    return tuple(rows)


def primary(row):
    return row[0] - row[1]


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 12)
