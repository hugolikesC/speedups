"""Total handling charges in cents for a bakery's weekly wholesale roll orders.

The customer adds a fixed number of rolls per delivery. Even a partly
filled tray requires handling. An introductory per-tray price expires
after a set number of deliveries. Trays beyond the first rack earn a
discount at either price. Some shops also need a hired trolley starting
at a specified load. Long runs extrapolate the same order growth and terms.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.choice((12, 15, 18, 20, 24))
    initial = rng.randint(3 * capacity, 6 * capacity)
    growth = rng.randint(2, capacity - 1)

    weeks = rng.choice((4, 6, 8, 12, 16, 26))
    standard = rng.randint(45, 90)
    introductory = standard - rng.randint(5, 15)
    price = ("if", "x", "<", 0, 1, -weeks, introductory, standard)

    rack = rng.choice((8, 10, 12, 15))
    discount = rng.randint(4, 12)
    credit = ("if", "y", ">", 0, 1, -rack,
              ("*", discount, ("-", "y", rack)), 0)

    trolley = 0
    if rng.randrange(2):
        minimum = rack + rng.randint(4, 10)
        hire = rng.randrange(150, 451, 25)
        trolley = ("if", "y", ">=", 0, 1, -minimum, hire, 0)

    handling = ("-", ("*", price, "y"), credit)
    # Shift by one less than a full tray to round the quantity up.
    return n, growth, initial + capacity - 1, capacity, ("+", handling, trolley)


def direct(n, a, b, d, expr):
    _, (_, (_, price, _), credit), trolley = expr
    weeks, introductory, standard = -price[5], price[6], price[7]
    rack, discount = -credit[5], credit[6][1]
    minimum, hire = (-trolley[5], trolley[6]) if trolley else (0, 0)

    rolls = b - d + 1
    total = 0
    for week in range(n):
        trays, leftover = divmod(rolls, d)
        if leftover:
            trays += 1
        rate = introductory if week < weeks else standard
        first_rack = min(trays, rack)
        total += rate * first_rack + (rate - discount) * (trays - first_rack)
        if hire and trays >= minimum:
            total += hire
        rolls += a
    return total
