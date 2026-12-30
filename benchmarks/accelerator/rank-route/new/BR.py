import random


TITLE = "Toy repair parts tray by pickup round and drawer"
DESCRIPTION = (
    "A volunteer fills a twelve-compartment tray with one parts request per "
    "compartment for the toy repair benches. Requests are ordered by earliest "
    "pickup round, then by drawer label, with arrival order breaking ties."
)


def make(n, seed):
    rng = random.Random(seed)
    # Drawer label, part name and maximum quantity for one repair.
    stock = (
        ("A01", "wooden wheel", 4),
        ("A02", "axle", 2),
        ("A10", "train coupler", 2),
        ("B01", "gear", 3),
        ("B04", "winding key", 1),
        ("B07", "hinge", 2),
        ("C02", "felt patch", 3),
        ("C03", "stuffing pouch", 2),
        ("C11", "thread spool", 1),
    )
    requests = []
    for ticket in range(1, n + 1):
        drawer, part, maximum = rng.choice(stock)
        pickup = rng.randint(1, 4)
        quantity = rng.randint(1, maximum)
        bench = rng.randint(1, 6)
        requests.append((pickup, drawer, part, quantity, bench, ticket))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 12)
