"""Parcel handling charges as a depot changes rates twice during a day.

Batch x brings 2*x+1 parcels, so earlier batches brought x squared.
The tariff compares those arrivals plus the opening carryover with a
target of pace parcels per elapsed slot. If arrivals exceed the target,
the whole new batch pays a higher price per parcel. Both prices are in
cents. The carryover affects the rate but was billed the previous day.

The depot starts above target. Its target catches up by the midpoint
of the first pace slots. Growing batches then put it above target again
by slot pace, giving both price changes whenever the day has three or
more slots.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    pace = max(2, n * rng.randint(62, 79) // 100)
    # Carry at most one tray. For short days limit that load to about
    # half the largest lead the target can have over today's arrivals.
    tray = rng.randint(12, 40)
    carry = min(tray, max(1, pace * pace // 8))
    normal = rng.randint(3, 8)
    rush = normal + rng.randint(2, 6)
    source = ("sum(rush * (2 * x + 1) if x**2 + carry > pace * x "
              "else normal * (2 * x + 1) for x in range(n))")
    return source, dict(n=n, carry=carry, pace=pace, normal=normal, rush=rush)


def direct(params):
    n = params["n"]
    carry, pace = params["carry"], params["pace"]
    normal, rush = params["normal"], params["rush"]
    total = 0
    for x in range(n):
        price = rush if x*x + carry > pace*x else normal
        total += price * (2*x + 1)
    return total
