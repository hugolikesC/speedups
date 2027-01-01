"""Net relief staff needed at a festival ticket desk over equal time slots.

Positive staff-slots mean borrowing workers from other desks. Negative
staff-slots mean workers can help elsewhere. The net total alone does
not guarantee coverage at every moment.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    normal = rng.randint(5, 9)
    quiet = normal - rng.randint(2, 3)
    rush = normal + rng.randint(2, 5)

    # The demand index (x-rise)*(fall-x) crosses zero twice.
    # Exactly at either crossing the desk needs its normal staffing.
    rise = rng.randint(1, n // 4)
    fall = rng.randint(3 * n // 4, n - 2)
    b, c = rise + fall, -rise * fall
    demand = ("if", ">", -1, b, c, rush, ("if", "<", -1, b, c, quiet, normal))

    # During a scanner outage one attendant stays to redirect visitors.
    # Keep at least one busy slot on either side of the interruption.
    first = rng.randint(rise + 2, fall - 2)
    last = rng.randint(first, fall - 2)
    needed = ("if", "<=", 1, -first - last, first * last, 1, demand)

    handover = rng.randint(rise + 1, fall)
    roster = ("if", "<", 0, 1, -handover, normal + 1, normal - 1)
    return n, ("-", needed, roster)


def _endpoints(pair_sum, product):
    gap = isqrt(pair_sum * pair_sum - 4 * product)
    return (pair_sum - gap) // 2, (pair_sum + gap) // 2


def direct(n, expr):
    _, needed, roster = expr
    first, last = _endpoints(-needed[3], needed[4])
    attendant, demand = needed[5:]
    rise, fall = _endpoints(demand[3], -demand[4])
    rush = demand[5]
    quiet, normal = demand[6][5:]
    handover, early, late = -roster[4], roster[5], roster[6]
    total = 0
    for slot in range(n):
        if first <= slot <= last:
            staff = attendant
        elif slot < rise or slot > fall:
            staff = quiet
        elif slot == rise or slot == fall:
            staff = normal
        else:
            staff = rush
        total += staff - (early if slot < handover else late)
    return total
