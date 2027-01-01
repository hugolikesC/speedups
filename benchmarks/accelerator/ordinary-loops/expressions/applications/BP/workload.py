"""Estimate net billing in cents for cardboard collections.

A recycler models one pickup of each whole number of bales on a rate sheet.
Loads up to the weight limit incur a pickup fee and a charge per kilogram.
For heavier loads the recycler pays for all the cardboard, so the customer
receives a credit. The total combines charges and credits across the sheet.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    bale_kg = rng.randint(12, 35)
    limit_kg = bale_kg + max(0, n - 1) * bale_kg * rng.randint(3, 7) // 10
    pickup_fee = rng.randint(500, 1500)
    handling_rate = rng.randint(2, 6)
    buy_rate = rng.randint(3, 9)
    return n + 1, bale_kg, limit_kg, pickup_fee, handling_rate, buy_rate


def total(stop, bale_kg, limit_kg, pickup_fee, handling_rate, buy_rate):
    return sum(
        pickup_fee + bales * bale_kg * handling_rate
        if bales * bale_kg <= limit_kg
        else -bales * bale_kg * buy_rate
        for bales in range(1, stop)
    )


def check(stop, bale_kg, limit_kg, pickup_fee, handling_rate, buy_rate):
    pickups = stop - 1
    billed = min(pickups, limit_kg // bale_kg)
    # Sum the consecutive bale counts for the two groups separately.
    billed_bales = billed * (billed + 1) // 2
    bought_bales = (pickups - billed) * (pickups + billed + 1) // 2
    fees = billed * pickup_fee + billed_bales * bale_kg * handling_rate
    return fees - bought_bales * bale_kg * buy_rate
