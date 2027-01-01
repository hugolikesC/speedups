"""Budget stamping press inspections in millionths of a dollar.

The press saves one force trace per stroke. Every inspection has a flat
fee. Near a planned die adjustment, each inspection also reviews all
traces since startup for signs of drift. The service bills each trace
again whenever it repeats that review.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    interval = rng.randint(6, 24)
    stop = (n + 1) * interval
    span = max(0, n - 1) * interval
    adjustment = interval + span * rng.randint(45, 55) // 100
    radius = n * interval * rng.randint(15, 24) // 100
    check_fee = rng.randint(700, 2600)
    trace_fee = rng.randint(1, 6)
    return interval, stop, adjustment, radius, check_fee, trace_fee


def total(interval, stop, adjustment, radius, check_fee, trace_fee):
    bill = 0
    for stroke in range(interval, stop, interval):
        if (stroke - adjustment) ** 2 <= radius ** 2:
            bill += check_fee + stroke * trace_fee
        else:
            bill += check_fee
    return bill


def check(interval, stop, adjustment, radius, check_fee, trace_fee):
    # Number inspections from one. Both ends of the review window count.
    inspections = max(0, (stop - 1) // interval)
    first = max(1, (adjustment - radius + interval - 1) // interval)
    last = min(inspections, (adjustment + radius) // interval)
    reviews = max(0, last - first + 1)

    # The archive grows by one batch between successive reviews.
    batches = reviews * (first + last) // 2
    return inspections * check_fee + batches * interval * trace_fee
