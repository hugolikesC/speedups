from random import Random


TITLE = "Aisle seat requests at a theatre ticket desk"
DESCRIPTION = (
    "The desk lists up to twelve aisle seat requests across its halls by "
    "earliest showtime, then by the minute each request arrived, preserving "
    "booking export order for ties."
)


def make(n, seed):
    rng = Random(seed)
    shows = (
        ("13:00", "Studio"), ("14:30", "Main Hall"), ("16:00", "Studio"),
        ("18:30", "Main Hall"), ("18:30", "Gallery"), ("20:00", "Studio"),
    )
    first_booking = rng.randrange(100000, 900000)
    rows = []
    for i in range(n):
        showtime, hall = rng.choice(shows)
        # The export covers requests from the first three hours after 09:00.
        received = rng.randrange(180)
        rows.append((showtime, received, hall, f"B{first_booking + i}"))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 12)
