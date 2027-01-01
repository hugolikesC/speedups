"""Forecast a heated workshop's electricity bill in cents.

The utility adds a winter surcharge per kWh. A separate relief credit
refunds that entire surcharge, even during the higher-use cold spell.
The supplier changes its underlying price during the cold spell.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    winter = rng.randint(1, n // 4)
    thaw = n - 1 - rng.randint(1, n // 4)
    first = rng.randint(winter + 1, (n - 1) // 2)
    last = rng.randint((n + 1) // 2, thaw - 1)
    change = rng.randint(first + 1, last)

    mild = rng.randint(34, 71)
    cold = mild + rng.randint(20, 55)
    old = rng.randint(12, 22)
    new = old + rng.randint(1, 5)
    extra = rng.randint(2, 6)

    # Both quadratic windows include their first and last billing days.
    usage = ("if", "<=", 1, -first - last, first * last, cold, mild)
    energy = ("if", "<", 0, 1, -change, old, new)
    surcharge = ("if", ">=", -1, winter + thaw, -winter * thaw, extra, 0)
    gross = ("*", usage, ("+", energy, surcharge))

    # The rebate ledger uses the program's start and end dates directly.
    credit = ("if", ">=", 0, 1, -winter,
              ("if", "<=", 0, 1, -thaw, ("*", -extra, usage), 0), 0)
    return n, ("+", gross, credit)


def direct(n, expr):
    _, gross, credit = expr
    _, usage, rates = gross
    _, energy, surcharge = rates
    _, _, _, b, c, cold, mild = usage
    first = (-b - isqrt(b * b - 4 * c)) // 2
    last = -b - first
    change, old, new = -energy[4], energy[5], energy[6]
    winter, thaw = -credit[4], -credit[5][4]
    extra, refund = surcharge[5], credit[5][5][1]

    bill = 0
    relief = 0
    for day in range(n):
        kwh = cold if first <= day <= last else mild
        bill += kwh * (old if day < change else new)
        if winter <= day <= thaw:
            bill += kwh * extra
            relief += kwh * refund
    return bill + relief
