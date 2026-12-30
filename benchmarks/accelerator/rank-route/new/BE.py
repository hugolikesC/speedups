from random import Random


TITLE = "Ice cream van stops by latest departure time"
DESCRIPTION = (
    "At noon an ice cream van dispatcher shortlists up to five stops by subtracting "
    "travel and service times from each requested finish time. Earlier departure "
    "deadlines take priority, with ties broken by shorter drives and then request order."
)

# Venue and booked service time in minutes.
_VISITS = (("courtyard", 10), ("picnic", 15), ("park", 20), ("sports field", 25))


def make(n, seed):
    rng = Random(seed)
    rows = []
    for request in range(n):
        venue, service = rng.choice(_VISITS)
        drive = rng.randint(3, 28)
        finish_by = rng.randrange(13 * 60, 18 * 60 + 1, 15)
        rows.append((finish_by, drive, service, venue, request))
    return tuple(rows)


def primary(row):
    return row[0] - row[1] - row[2]


def secondary(row):
    return row[1]


def limit(n):
    return min(5, n)
