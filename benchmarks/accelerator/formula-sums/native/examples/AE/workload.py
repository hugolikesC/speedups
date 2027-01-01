"""Estimate the laundry bill in cents for returned bundles of linen.

A depot checks in equal bundles of sheets one at a time. Bundle x, numbered
from zero, finishes after (x + 1) check-in intervals. Bundles ready by the
truck's departure minute travel at the regular rate per sheet. Later ones
need express service with an extra charge per sheet.
"""

from random import Random


SOURCE = (
    "sum(sheets * rate if (x + 1) * minutes <= cutoff "
    "else sheets * (rate + rush) for x in range(n))"
)


def generate(seed, n, h):
    rng = Random(seed)
    minutes = rng.randint(2, 8)
    # The truck leaves halfway to three quarters through the planned shift.
    cutoff = n * minutes * rng.randint(50, 75) // 100
    return SOURCE, {
        "n": n,
        "minutes": minutes,
        "cutoff": cutoff,
        "sheets": rng.choice((8, 10, 12, 16, 20)),
        "rate": rng.randint(15, 40),
        "rush": rng.randint(5, 18),
    }


def direct(params):
    regular = params["sheets"] * params["rate"]
    surcharge = params["sheets"] * params["rush"]
    elapsed = 0
    bill = 0
    for _ in range(params["n"]):
        elapsed += params["minutes"]
        bill += regular
        if elapsed > params["cutoff"]:
            bill += surcharge
    return bill
