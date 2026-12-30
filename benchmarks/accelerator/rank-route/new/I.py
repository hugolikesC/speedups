from random import Random

TITLE = "Shared kiln firing slots for a pottery cooperative"
DESCRIPTION = (
    "The next firing has room for twelve standard trays, one per potter. "
    "Potters with fewer slots granted in the past four weeks go first, "
    "then those requesting earlier pickup, with ties kept in sign-up order."
)


def make(n, seed):
    rng = Random(seed)
    first_ticket = rng.randrange(100000, 900000)
    contents = ("cups", "small bowls", "tiles", "coasters", "ring dishes")
    requests = []
    for i in range(n):
        recent_slots = rng.choice((0, 0, 0, 1, 1, 2, 3, 4))
        days_to_pickup = rng.randint(3, 21)
        ticket = f"K{first_ticket + i:06d}"
        requests.append((recent_slots, days_to_pickup, ticket, rng.choice(contents)))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 12)
