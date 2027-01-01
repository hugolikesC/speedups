"""Count a bookshop assistant's shelving steps over n consecutive days.

Each cart takes one walk from the sorting bench to the shelves and back.
On restocking days a delivery crew handles all the carts. The first day of
the log and the restocking day are zero-based positions in a delivery cycle.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    period = rng.choice((3, 4, 5, 7, 10, 14))
    first_day = rng.randrange(period)
    restock_day = rng.randrange(period)
    carts = rng.randint(3, 12)
    steps_one_way = rng.randint(6, 24)
    return n, period, first_day, restock_day, carts, steps_one_way


def total(n, period, first_day, restock_day, carts, steps_one_way):
    return sum(
        2 * carts * steps_one_way
        for i in range(n)
        if (i + first_day) % period != restock_day
    )


def check(n, period, first_day, restock_day, carts, steps_one_way):
    # Locate the next delivery and remove only the scheduled delivery dates.
    first_delivery = restock_day - first_day
    if first_delivery < 0:
        first_delivery += period
    assistant_days = n
    for _ in range(first_delivery, n, period):
        assistant_days -= 1
    walks = assistant_days * carts
    return walks * (steps_one_way + steps_one_way)
