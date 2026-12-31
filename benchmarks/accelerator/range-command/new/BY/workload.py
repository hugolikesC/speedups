"""Staff time for a two-lane parcel sorting rehearsal."""

from random import Random


SOURCE = (
    "sum(reset + 3 * load * scan + (narrow + wide) * review + repacked * wrap "
    "for load in range(n) for narrow in range(load + 1) "
    "for wide in range(2 * load + 1) for repacked in range(narrow + wide + 1))"
)


def generate(seed, n):
    rng = Random(seed)
    return {
        "n": n,
        "reset": rng.randint(25, 90),
        "scan": rng.randint(1, 5),
        "review": rng.randint(6, 20),
        "wrap": rng.randint(15, 55),
    }


def direct(params):
    n = params["n"]
    reset, scan = params["reset"], params["scan"]
    review, wrap = params["review"], params["wrap"]
    return sum(reset + 3 * load * scan + (narrow + wide) * review + repacked * wrap
               for load in range(n)
               for narrow in range(load + 1)
               for wide in range(2 * load + 1)
               for repacked in range(narrow + wide + 1))


def specialist(params):
    """Sum run, scan and repacking counts over all load levels."""
    n = params["n"]
    square = n * n
    pair = n * (n + 1)
    triple = pair * (n - 1)
    runs = pair * (9 * square - n - 2) // 12
    scanned = 3 * triple * (24 * square + 5 * n - 6) // 40
    repacked = triple * (16 * square + 5 * n - 4) // 30
    # For s flagged packages each of the s+1 runs reviews all s. Repacking
    # counts range from zero to s, so their total is half the review count.
    return (runs * params["reset"] + scanned * params["scan"]
            + repacked * (2 * params["review"] + params["wrap"]))
