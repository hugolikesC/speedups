"""Budget rain barrel rental and watering rounds at a plant nursery.

One new bed opens each week. The nursery reserves a fixed number of
litres per bed and rents whole barrels, paying extra for space beyond
its own rack. During one or two short growing seasons a caretaker checks
every barrel tap on each watering day. All charges are in cents.
"""

from random import Random


def _season(start, finish, otherwise):
    # Both endpoints count. The five-week schedule peaks at five watering
    # days per week and the six-week schedule peaks at seven.
    days = ("+", 1, ("*", ("-", "x", start), ("-", finish, "x")))
    return ("if", "x", "<=", 1, -(start + finish), start * finish, days, otherwise)


def generate(seed, n):
    """Return the weekly reserve rule and total cost expression."""
    rng = Random(seed)
    per_bed = rng.choice((20, 25, 30, 40, 50))
    capacity = rng.choice((100, 125, 150, 200))
    initial = rng.randint(6, 14) * per_bed
    spaces = rng.choice((8, 10, 12))
    rent = rng.randint(75, 160)
    overflow = rng.randint(30, 65)
    tap_fee = rng.randint(4, 12)

    days = 0
    if rng.randrange(2):
        autumn = rng.randint(18, 24)
        days = _season(autumn, autumn + rng.randint(4, 5), days)
    spring = rng.randint(2, 6)
    days = _season(spring, spring + rng.randint(4, 5), days)

    extra = ("if", "y", ">", 0, 1, -spaces, ("*", overflow, ("-", "y", spaces)), 0)
    storage = ("+", ("*", rent, "y"), extra)
    rounds = ("*", ("*", tap_fee, "y"), days)
    return n, per_bed, initial + capacity - 1, capacity, ("+", storage, rounds)


def direct(n, a, b, d, expr):
    """Price the actual barrel count and scheduled tap checks week by week."""
    _, storage, rounds = expr
    rent = storage[1][1]
    extra = storage[2]
    spaces, overflow = -extra[5], extra[6][1]
    tap_fee, season = rounds[1][1], rounds[2]

    # Read the endpoint leaves and use the nursery's weekly calendars.
    calendar = {}
    while season:
        factors = season[6][2]
        start, finish = factors[1][2], factors[2][1]
        days = (1, 4, 5, 4, 1) if finish - start == 4 else (1, 5, 7, 7, 5, 1)
        for week, visits in enumerate(days, start):
            calendar[week] = visits
        season = season[7]

    litres = b - d + 1
    total = 0
    for week in range(n):
        barrels, leftover = divmod(litres, d)
        if leftover:
            barrels += 1
        total += rent * barrels
        if barrels > spaces:
            total += overflow * (barrels - spaces)
        total += calendar.get(week, 0) * tap_fee * barrels
        litres += a
    return total
