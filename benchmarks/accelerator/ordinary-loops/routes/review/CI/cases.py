"""Test what happens when only part of a price calculation is defined.

A branch can leave a bad price unused until the last visit. An earlier
assignment still runs even if its result is ignored. A zero adjustment can
produce a float or raise when its reciprocal factor has a zero denominator.
"""


def surcharge(n, start, extra):
    bill = 250
    for i in range(n):
        price = 8 if i < start else 8 + extra
        bill += price
    return bill


def quote_first(n, start, units):
    bill = 15
    for i in range(n):
        quote = i // units
        if i >= start:
            bill += quote
        else:
            bill += i
    return bill


def quote_on_demand(n, start, units):
    bill = 15
    for i in range(n):
        if i >= start:
            bill += i // units
        else:
            bill += i
    return bill


def adjustment(n, start, deadline, credit):
    bill = 250
    for i in range(n):
        rebate = credit * (deadline - i)**-1 if i >= start else 0
        bill += 8 - rebate
    return bill


def rising_rate(n, start):
    bill = 250
    for i in range(n):
        # The first visit must set the rate before a later visit reads it.
        price = price + 1 if i >= start else 8
        bill += price
    return bill


def cases():
    return [
        (surcharge, (650, 649, 3), {}),
        (surcharge, (650, 649), {"extra": 0.0}),
        (surcharge, (650, 650, None), {}),
        (surcharge, (650, 649, None), {}),
        (quote_first, (0, 0, 0), {}),
        (quote_first, (600, 600, 0), {}),
        (quote_on_demand, (600, 600, 0), {}),
        (quote_on_demand, (601, 600, 0), {}),
        (quote_on_demand, (601, 600, 3), {}),
        (quote_on_demand, (601, 600, 3.0), {}),
        (adjustment, (6, 6, 5, 0), {}),
        (adjustment, (725, 720, 725, 0), {}),
        (adjustment, (726, 720, 725, 0), {}),
        (rising_rate, (0, 0), {}),
        (rising_rate, (3, 0), {}),
        (rising_rate, (700, 698), {}),
    ]
