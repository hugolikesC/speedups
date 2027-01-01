"""Budget a series of beehive transport bookings in cents.

One load leaves each day. The contract adds a fixed number of hives to
each successive load. A special handling crew charges a higher rate per
hive during an inclusive block of dates. The carrier charges by the rack,
including partial racks. Racks beyond the standard allowance incur extra
loading fees. Some depots also charge a second crew callout on large loads.
Long horizons extrapolate this synthetic tariff for arithmetic tests.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.choice((4, 5, 6, 8))
    initial = rng.randint(1, 2 * capacity)
    growth = rng.randint(1, 3)
    opening = rng.randint(3, 18)
    closing = opening + rng.randint(3, 12)
    regular = rng.randint(65, 140)
    special = regular + rng.randint(30, 90)
    freight = rng.randint(375, 620)
    allowance = rng.randint(2, 6)
    loading = rng.randint(120, 320)

    # (x - opening)*(x - closing) is nonpositive on both dates and between.
    rate = ("if", "x", "<=", 1, -(opening + closing), opening * closing,
            special, regular)
    hives = ("+", initial, ("*", growth, "x"))
    handling = ("*", hives, rate)
    extra = ("if", "y", ">", 0, 1, -allowance,
             ("*", loading, ("-", "y", allowance)), 0)
    callout = 0
    if rng.randrange(2):
        threshold = allowance + rng.randint(3, 7)
        callout = ("if", "y", ">=", 0, 1, -threshold, rng.randint(3500, 8500), 0)

    transport = ("+", ("*", freight, "y"), ("+", extra, callout))
    # One rack is billed for any leftover hives.
    return n, growth, initial + capacity - 1, capacity, ("+", handling, transport)


def direct(n, a, b, d, expr):
    _, handling, transport = expr
    _, _, _, _, linear, constant, special, regular = handling[2]
    span = isqrt(linear * linear - 4 * constant)
    opening = (-linear - span) // 2
    closing = opening + span
    freight = transport[1][1]
    _, extra, callout = transport[2]
    allowance = -extra[5]
    loading = extra[6][1]

    total = 0
    initial = b - d + 1
    for x in range(n):
        hives = initial + a * x
        full, spare = divmod(hives, d)
        racks = full + (1 if spare else 0)
        rate = special if opening <= x <= closing else regular
        total += hives * rate + racks * freight
        if racks > allowance:
            total += (racks - allowance) * loading
        if callout and racks >= -callout[5]:
            total += callout[6]
    return total
