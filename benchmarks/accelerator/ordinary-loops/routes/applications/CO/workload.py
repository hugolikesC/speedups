"""Forecast the crew bill in cents for an expanding warehouse network.

Each month adds one depot and one monthly crew shift per depot. Each shift
costs $1,800 plus a signed adjustment and a fixed number of overtime hours.
Negative adjustments are volume discounts and positive ones are peak fees.
The cutover counts how many months use the old hourly overtime rate.
Long horizons extrapolate this rollout for arithmetic tests.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    depots = rng.randint(1, 12)
    shifts = rng.randint(4, 20)
    hours = rng.randint(1, 3)
    adjustment = 500 * rng.choice((-24, -16, -12, -5, 0, 4, 8))
    old_rate = rng.randrange(33000, 39500, 500)
    new_rate = old_rate + rng.choice((-1500, -1000, 2000, 3000, 5000))
    cutover = rng.randint(0, min(n + 2, 10**7))
    return n, depots, shifts, hours, adjustment, old_rate, new_rate, cutover


def total(n, depots, shifts, hours, adjustment, old_rate, new_rate, cutover):
    bill = 0
    for i in range(n):
        bookings = (depots + i) * (shifts + i)
        rate = old_rate if i < cutover else new_rate
        shift_price = 180000 + adjustment + hours * rate
        bill += bookings * shift_price
    return bill


def check(n, depots, shifts, hours, adjustment, old_rate, new_rate, cutover):
    # Sum the constant, linear and square terms of the booking count.
    def booked(months):
        linear = months * (months - 1) // 2
        squares = months * (months - 1) * (2 * months - 1) // 6
        return months * depots * shifts + (depots + shifts) * linear + squares

    count = booked(n)
    before = booked(min(n, cutover))
    regular = (8 * 22500 + adjustment) * count
    overtime = hours * (old_rate * before + new_rate * (count - before))
    return regular + overtime
