"""Total the staging fees in cents for one pickup each day.

A depot puts a shipment in the pickup bay at the last clock mark at or
before pickup. It charges per minute spent there. A pickup right on a
mark costs nothing. The first pickup is a signed number of minutes from
noon, and the clock time shifts by a fixed number of minutes each day.
"""


from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Marks divide the hour evenly, so noon is always a mark.
    interval = rng.choice((15, 20, 30, 60))
    offset = rng.randint(-24, 24)
    daily_shift = rng.choice((-1, 1)) * rng.randint(interval // 6, interval // 3)
    cents_per_minute = rng.randint(5, 18)
    return n, offset, daily_shift, interval, cents_per_minute


def total(n, offset, daily_shift, interval, cents_per_minute):
    total = 0
    for i in range(n):
        total += cents_per_minute * ((daily_shift * i + offset) % interval)
    return total


def check(n, offset, daily_shift, interval, cents_per_minute):
    # Move the staging mark in whole intervals as pickup times change.
    pickup = offset
    mark = 0
    minutes = 0
    for _ in range(n):
        while mark > pickup:
            mark -= interval
        while mark + interval <= pickup:
            mark += interval
        minutes += pickup - mark
        pickup += daily_shift
    return minutes * cents_per_minute
