"""Projector rental cash flow in cents, starting on pickup day.

The shop took a refundable deposit at reservation, before this ledger
opens. Inspection releases that money back to the customer. The ledger
covers the booked term and an equally long follow-up period, rounded up.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    due = n // 2
    discount = rng.randint(1, due // 2)
    returned = rng.randint(discount + 1, due - 1)
    inspected = returned + rng.randint(0, 1)
    daily = 100 * rng.randint(35, 65)
    extended = daily - 100 * rng.randint(5, 15)
    deposit = 5000 * rng.randint(2, 6)

    # The full tariff restores the daily price at expiry, then raises
    # it after two reminders. Early return makes all three switches idle.
    first = due + due // 4
    second = due + due // 2
    overdue = ("if", "<", 0, 1, -second, daily + 1500, 2 * daily)
    grace = ("if", "<", 0, 1, -first, daily, overdue)
    term = ("if", "<", 0, 1, -due, extended, grace)
    rate = ("if", "<", 0, 1, -discount, daily, term)
    refund = ("if", "==", 0, 1, -inspected, -deposit, 0)
    return n, ("if", "<", 0, 1, -returned, rate, refund)


def direct(n, expr):
    returned, rate, refund = -expr[4], expr[5], expr[6]
    inspected, deposit = -refund[4], -refund[5]
    discount, daily, term = -rate[4], rate[5], rate[6]
    due, extended, grace = -term[4], term[5], term[6]
    first, expired, overdue = -grace[4], grace[5], grace[6]
    second, reminder, final = -overdue[4], overdue[5], overdue[6]

    cash = 0
    for day in range(n):
        if day == inspected:
            cash -= deposit
        if day >= returned:
            continue
        if day < discount:
            cash += daily
        elif day < due:
            cash += extended
        elif day < first:
            cash += expired
        elif day < second:
            cash += reminder
        else:
            cash += final
    return cash
