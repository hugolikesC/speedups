"""Estimate the net electricity credit for a solar farm as exports rise.

The meter records watt-hours. Each interval earns the price in effect at
its start. When the price turns negative the farm pays to export. Both
the initial price and the later fee are positive amounts in millionths
of a dollar per watt-hour. The net credit uses millionths of a dollar.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    minutes = rng.choice((5, 10, 15))
    change_minute = n * minutes * rng.randint(32, 66) // 100
    first_wh = rng.randint(250, 5000)
    rise_wh = rng.randint(1, 12)
    price = rng.randint(30, 130)
    fee = rng.randint(2, 42)
    return n, minutes, change_minute, first_wh, rise_wh, price, fee


def total(intervals, minutes, change_minute, first_wh, rise_wh, price, fee):
    credit = 0
    for slot in range(intervals):
        if slot * minutes < change_minute:
            credit += (first_wh + slot * rise_wh) * price
        else:
            credit -= (first_wh + slot * rise_wh) * fee
    return credit


def check(intervals, minutes, change_minute, first_wh, rise_wh, price, fee):
    # A change partway through an interval first affects the next one.
    paid = min(intervals, max(0, (change_minute + minutes - 1) // minutes))
    paid_wh = paid * (2 * first_wh + (paid - 1) * rise_wh) // 2
    all_wh = intervals * first_wh + rise_wh * intervals * (intervals - 1) // 2
    return paid_wh * price - (all_wh - paid_wh) * fee
