import random
from datetime import date, timedelta


TITLE = "Island ferry cargo manifests in unloading order"
DESCRIPTION = (
    "A ferry operator prints every consignment by scheduled departure and then "
    "by the order of destination piers along the route. Cargo for the same "
    "sailing and pier stays in booking order."
)
_ROUTE = ("Slate Quay", "Beacon Pier", "Gull Point")


def make(n, seed):
    rng = random.Random(seed)
    day = date(2032, 1, 1) + timedelta(days=rng.randrange(365))
    batch = rng.randrange(1000, 10000)
    rows = []
    while len(rows) < n:
        bookings = min(n - len(rows), rng.randint(18, 36))
        for _ in range(bookings):
            # Most bookings are for one of the next two days.
            sailing = day + timedelta(days=rng.choice((1, 1, 1, 2, 2, 3, 4)))
            departure = sailing.isoformat() + rng.choice((" 08:30", " 15:00"))
            pier = rng.choice(_ROUTE)
            packing = rng.choice(("cartons", "crates", "rolls", "pallets"))
            reference = f"F{batch}-{len(rows) + 1:04d}"
            rows.append((reference, departure, pier, packing, rng.randint(1, 5)))
        day += timedelta(days=1)
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return _ROUTE.index(row[2])


def limit(n):
    return None
