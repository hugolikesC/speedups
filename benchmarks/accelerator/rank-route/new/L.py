import random

TITLE = "Hostel laundry bags for the next cart"
DESCRIPTION = (
    "A hostel stages up to twelve bags for the next laundry cart, earliest "
    "promised pickup first. Within each pickup slot, longer combined wash "
    "and dry times take priority, with ties kept in intake order."
)


def make(n, seed):
    rng = random.Random(seed)
    # The checkout slot at ten attracts more bookings.
    pickups = ("08:00", "10:00", "10:00", "13:00", "17:00", "20:00")
    programs = (
        ("express", 25, 20),
        ("mixed", 40, 30),
        ("cotton", 55, 40),
        ("gentle", 35, 45),
    )
    rows = []
    for ticket in range(1, n + 1):
        pickup = rng.choice(pickups)
        program, wash, dry = rng.choice(programs)
        dry += rng.choice((0, 10, 20))
        rows.append((f"Bag-{ticket:04d}", pickup, wash, dry, program))
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return -(row[2] + row[3])


def limit(n):
    return min(n, 12)
