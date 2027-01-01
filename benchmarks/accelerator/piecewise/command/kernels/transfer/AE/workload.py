"""Round-trip delivery charges in cents during a receiving dock closure.

A wholesaler diverts a block of loads to a more distant depot. The carrier
discounts later trips as the number of completed deliveries grows. Each
discount applies to the whole trip, including the empty return journey.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    # The first volume break falls during the diversion. The second
    # follows reopening. Neither changes the price of earlier loads.
    divert = draw(1, n // 4)
    first = draw(n // 4 + 1, n // 2)
    reopen = draw(n // 2 + 1, 3 * n // 4)
    second = draw(3 * n // 4 + 1, n - 1)

    usual = draw(12, 40)
    alternate = usual + draw(6, 35)
    last = reopen - 1
    # The two roots delimit the diverted trips, inclusive.
    outbound = ("if", "<=", 1, -divert - last, divert * last, alternate, usual)
    kilometres = ("*", 2, outbound)

    base = draw(115, 195)
    saving = draw(5, 15)
    larger = saving + draw(4, 12)
    # Credits are negative cents per kilometre. The larger replaces the first.
    credit = ("if", ">=", 0, 1, -second, -larger,
              ("if", ">=", 0, 1, -first, -saving, 0))
    return n, ("*", kilometres, ("+", base, credit))


def direct(n, expr):
    _, (_, legs, outbound), (_, base, credit) = expr
    _, _, _, b, c, alternate, usual = outbound
    span = isqrt(b * b - 4 * c)
    divert = (-b - span) // 2
    reopen = (-b + span) // 2 + 1
    second, larger, initial = -credit[4], -credit[5], credit[6]
    first, saving = -initial[4], -initial[5]

    total = 0
    for completed in range(n):
        km = alternate if divert <= completed < reopen else usual
        if completed < first:
            price = base
        elif completed < second:
            price = base - saving
        else:
            price = base - larger
        total += legs * km * price
    return total
