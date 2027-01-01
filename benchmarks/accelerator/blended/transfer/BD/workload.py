"""Forecast daily charges for a warehouse queue against its ready-stock target.

The queue starts above target. Planned releases exceed incoming supply by
a fixed number of items each day. At the start of each day, credit only
full trays of surplus and charge a full tray for any partial shortfall.
A negative balance records unmet commitments carried forward.

The warehouse pays storage per surplus tray and a service penalty per
missing tray. The contract raises the penalty once or twice after the
forecast shortfall begins. A daily stock check also costs a fixed fee
whenever the tray balance falls outside the agreed tolerance in either
direction. The result is the sum of all daily charges in cents.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    tray = rng.choice((6, 8, 12, 18, 24))
    drain = rng.randint((tray + 2) // 3, tray - 1)
    opening = rng.randint(9, 23) * tray + rng.randrange(tray)

    storage = rng.randint(1, 5)
    standard = rng.randint(8, 18)
    raised = standard + rng.randint(5, 12)
    tolerance = rng.randint(2, 7)
    check_fee = rng.randint(120, 360)

    # A zero balance exactly meets the target. Count the grace period
    # from the first day with a strictly negative balance.
    first_short = opening // drain + 1
    increase = first_short + rng.randint(3, 10)
    later = raised
    if rng.randrange(2):
        second_increase = increase + rng.choice((7, 14, 21))
        final_rate = raised + rng.randint(12, 30)
        later = ("if", "x", ">=", 0, 1, -second_increase, final_rate, raised)
    rate = ("if", "x", ">=", 0, 1, -increase, later, standard)

    shortage = ("*", rate, ("-", 0, "y"))
    surplus = ("*", storage, "y")
    daily = ("if", "y", "<", 0, 1, 0, shortage, surplus)
    review = ("if", "y", ">", 1, 0, -tolerance * tolerance, check_fee, 0)
    return n, -drain, opening, tray, ("+", daily, review)


def direct(n, a, b, d, expr):
    """Apply the contract day by day, carrying the balance in items."""
    _, daily, review = expr
    storage = daily[7][1]
    rate = daily[6][1]
    increase, later, standard = -rate[5], rate[6], rate[7]
    if type(later) is tuple:
        second_increase, final_rate, raised = -later[5], later[6], later[7]
    else:
        second_increase, final_rate, raised = n, later, later
    tolerance, check_fee = isqrt(-review[5]), review[6]

    cents = 0
    items = b
    for day in range(n):
        trays = items // d
        if trays < 0:
            if day < increase:
                price = standard
            elif day < second_increase:
                price = raised
            else:
                price = final_rate
            cents += (-trays) * price
        else:
            cents += storage * trays
        if abs(trays) > tolerance:
            cents += check_fee
        items += a
    return cents
