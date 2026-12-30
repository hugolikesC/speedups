import random


TITLE = "Reassigning borrowed power tools by handoff margin"
DESCRIPTION = (
    "A dispatch desk reviews up to twelve borrowed power tools for reassignment. "
    "The smallest time margin between expected delivery and the next booking "
    "comes first, with earlier bookings breaking ties."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for number in range(1, n + 1):
        # Booking and return times are minutes after midnight on the same day.
        booking = rng.randrange(600, 1080, 30)
        expected_return = booking - rng.randrange(15, 95, 5)
        transfer_minutes = rng.randrange(5, 50, 5)
        kind = rng.choice(("DRILL", "SAW", "SANDER", "DRIVER"))
        asset_tag = f"{kind}-{number:05d}"
        rows.append((booking, expected_return, transfer_minutes, asset_tag))
    return tuple(rows)


def primary(row):
    # A negative margin means the tool is expected to arrive late.
    return row[0] - row[1] - row[2]


def secondary(row):
    return row[0]


def limit(n):
    return min(n, 12)
