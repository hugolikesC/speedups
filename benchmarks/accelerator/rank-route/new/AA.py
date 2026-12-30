from random import Random


TITLE = "Trailer bay shortlist for a hot-air balloon basket"
DESCRIPTION = (
    "A dispatcher shortlists up to three trailer bays that fit the same hot-air "
    "balloon basket. Earlier departures come first, with smaller bay areas "
    "preferred on ties to leave larger spaces available."
)


def make(n, seed):
    rng = Random(seed)
    # Departure minute after midnight, bay length and width in cm, offer tag.
    return tuple(
        (
            rng.randrange(420, 1140, 30),
            rng.choice((180, 200, 220, 240)),
            rng.choice((140, 150, 160, 180)),
            f"Bay-{offer:04d}",
        )
        for offer in range(1, n + 1)
    )


def primary(row):
    return row[0]


def secondary(row):
    return row[1] * row[2]


def limit(n):
    return min(3, n)
