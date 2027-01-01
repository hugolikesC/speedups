"""Budget a packaging line's maintenance reserve in tenths of a cent.

The rate per batch rises by a fixed amount each service period. An inspection
records the rate at the start of period zero. The preceding minute belongs
to period -1. Each batch pays the rate in effect when it starts.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    batch_minutes = rng.randint(3, 9)
    period_minutes = 60 * rng.choice((200, 250, 400, 500))
    last_start = (n - 1) * batch_minutes
    inspection = max(1, last_start * rng.randint(30, 65) // 100)
    rate = rng.randrange(1750, 2601, 25)
    increase = rng.randint(1, 3)
    return n, batch_minutes, inspection, period_minutes, rate, increase


def total(batches, batch_minutes, inspection, period_minutes, rate, increase):
    budget = 0
    for batch in range(batches):
        period = (batch * batch_minutes - inspection) // period_minutes
        budget += rate + period * increase
    return budget


def check(batches, batch_minutes, inspection, period_minutes, rate, increase):
    # Start at the inspection rate. Each earlier boundary discounts all
    # starts before it. Each later one adds a step to starts on or after it.
    stop = batches * batch_minutes
    discounts = 0
    for boundary in range(inspection, 0, -period_minutes):
        discounts += len(range(0, min(stop, boundary), batch_minutes))

    surcharges = 0
    for boundary in range(inspection + period_minutes, stop, period_minutes):
        surcharges += batches - len(range(0, boundary, batch_minutes))
    return rate * batches + increase * (surcharges - discounts)
