"""District cooling bill in cents during a temporary surge in demand.

Each minute a meter records kilowatt-hours of cooling delivered.
The utility charges a higher price per kilowatt-hour for part of the run.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Four distinct changes leave minutes at all four load and price pairs.
    start, peak, stop, end = sorted(rng.sample(range(1, n), 4))
    if rng.randrange(2):
        start, peak, stop, end = peak, start, end, stop
    normal = rng.randint(15, 90)
    busy = normal + rng.randint(5, 60)
    rate = rng.randint(5, 15)
    premium = rate + rng.randint(2, 9)

    # Demand includes both roots, start and stop-1.
    load = ("if", "<=", 1, 1 - start - stop, start * (stop - 1), busy, normal)
    # Peak pricing excludes both roots, peak-1 and end.
    price = ("if", ">", -1, peak + end - 1, -(peak - 1) * end, premium, rate)
    return n, ("*", load, price)


def direct(n, expr):
    _, load, price = expr
    _, _, _, b, c, busy, normal = load
    _, _, _, e, f, premium, rate = price
    bill = 0
    for minute in range(n):
        energy = busy if minute * (minute + b) + c <= 0 else normal
        cents = premium if minute * (e - minute) + f > 0 else rate
        bill += energy * cents
    return bill
