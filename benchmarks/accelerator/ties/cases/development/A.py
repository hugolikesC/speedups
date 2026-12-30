import random


TITLE = "Depot parcel dispatch by consignment and loading tier"
DESCRIPTION = (
    "The depot dispatches parcels by ascending consignment code and then by "
    "loading tier from bottom to top, keeping scan order when both match."
)


def make(n, seed):
    rng = random.Random(seed)
    first = rng.randrange(100000, 900000)
    # One parcel in every 25 is a second box on an existing consignment.
    extra = n // 25
    codes = list(range(first, first + n - extra))
    codes.extend(rng.sample(codes, extra))
    rows = [
        (code, rng.randrange(3), f"PK{number:04d}")
        for number, code in enumerate(codes, 1)
    ]
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
