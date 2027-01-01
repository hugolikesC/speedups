"""Reconcile a car park bill in cents, starting with the most recent day.

A fleet parks another batch of vans each day. All vans stay to the end
of the booking. A fair midway through the booking raises the daily fee
per bay for its main day and an equal number of days on either side.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    fair_day = max(1, (n + 1) // 2)
    days_either_side = n * rng.randint(14, 22) // 100
    first_bays = rng.randint(6, 18)
    daily_arrivals = rng.randint(1, 4)
    normal_fee = 25 * rng.randint(16, 44)
    fair_fee = normal_fee + 25 * rng.randint(4, 22)
    return (n, fair_day, days_either_side, first_bays, daily_arrivals,
            normal_fee, fair_fee)


def total(last_day, fair_day, days_either_side, first_bays, daily_arrivals,
          normal_fee, fair_fee):
    cents = 0
    for day in range(last_day, 0, -1):
        bays = first_bays + (day - 1) * daily_arrivals
        if (day - fair_day) ** 2 <= days_either_side ** 2:
            cents += bays * fair_fee
        else:
            cents += bays * normal_fee
    return cents


def check(last_day, fair_day, days_either_side, first_bays, daily_arrivals,
          normal_fee, fair_fee):
    # Price every bay-day at the normal fee, then add just the surcharge.
    final_bays = first_bays + (last_day - 1) * daily_arrivals
    all_bay_days = last_day * (first_bays + final_bays) // 2
    start = max(1, fair_day - days_either_side)
    end = min(last_day, fair_day + days_either_side)
    count = max(0, end - start + 1)
    first = first_bays + (start - 1) * daily_arrivals
    last = first_bays + (end - 1) * daily_arrivals
    fair_bay_days = count * (first + last) // 2
    return all_bay_days * normal_fee + fair_bay_days * (fair_fee - normal_fee)
