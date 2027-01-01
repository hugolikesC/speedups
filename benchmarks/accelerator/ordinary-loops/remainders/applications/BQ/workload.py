"""Total handling fees in cents for scheduled parcel dispatches.

A sorter sends one parcel every few minutes. A priority lane handles
departures from minute zero through the last priority minute of each
recurring cycle, charging a surcharge on top of the regular fee. The
first dispatch can precede the reference opening, given as minute zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    cycle = rng.choice((15, 20, 30, 45))
    # Reserve one or more five-minute slots, up to half the cycle.
    last = 5 * rng.randint(1, cycle // 10) - 1
    spacing = rng.randint(2, 5)
    start = rng.randint(-12, 12)
    fee = rng.randint(8, 18)
    surcharge = rng.randint(3, 9)
    return n, spacing, start, cycle, last, fee, surcharge


def total(n, spacing, start, cycle, last, fee, surcharge):
    return sum(
        fee + surcharge if (spacing * i + start) % cycle <= last else fee
        for i in range(n)
    )


def check(n, spacing, start, cycle, last, fee, surcharge):
    # Walk the openings on an absolute timeline and count priority parcels.
    opening = (start // cycle) * cycle
    departure = start
    priority = 0
    for _ in range(n):
        if departure >= opening + cycle:
            opening += cycle
        if departure < opening + last + 1:
            priority += 1
        departure += spacing
    return n * fee + priority * surcharge
