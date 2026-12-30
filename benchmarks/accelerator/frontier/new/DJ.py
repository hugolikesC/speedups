import random


TITLE = "Theater costume warehouse picks for a 24-piece rolling rack"
DESCRIPTION = (
    "Fill a rolling rack with up to 24 costumes for dispatch. "
    "Pick by truck departure time, then by storage rack code, keeping requests "
    "for the same departure and rack in arrival order."
)


def make(n, seed):
    rng = random.Random(seed)
    garments = (
        "velvet cape", "satin waistcoat", "pleated skirt", "tailcoat",
        "linen tunic", "brocade gown", "striped blazer", "wool cloak",
    )
    first_ticket = rng.randrange(100000, 900000)
    requests = []
    for i in range(n):
        # Four daily departures over five days, in minutes from day one.
        departure = 1440 * rng.randrange(5) + rng.choice((480, 660, 840, 1020))
        aisle = rng.randrange(len(garments))
        rack = f"{'ABCDEFGH'[aisle]}-{rng.randint(1, 16):02d}"
        ticket = f"P{first_ticket + i:06d}"
        requests.append((departure, rack, garments[aisle], ticket))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 24)
