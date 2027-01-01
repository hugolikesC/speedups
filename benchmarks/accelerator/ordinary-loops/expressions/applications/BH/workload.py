"""Calculate a warehouse's monitoring bill in cents over a rack installation.

The warehouse pays a flat daily fee. If the number of monitored racks at
the start of a day exceeds the cutoff, a fixed credit reduces that day's
fee. The crew connects the same positive number of new racks each evening.

For example, three days starting with 8 racks and adding 2 each evening
have opening counts of 8, 10 and 12. With a cutoff of 10, only the third
day earns the credit.
"""


from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    initial_racks = rng.randint(4, 24)
    daily_growth = rng.randint(1, 4)
    cutoff = rng.choice((10, 20, 30, 50, 75))
    daily_fee = 100 * rng.randint(12, 40)
    credit = 25 * rng.randint(2, 16)
    return n, initial_racks, daily_growth, cutoff, daily_fee, credit


def total(days, initial_racks, daily_growth, cutoff, daily_fee, credit):
    bill = 0
    racks = initial_racks
    for day in range(days):
        bill += daily_fee
        if racks > cutoff:
            bill -= credit
        racks += daily_growth
    return bill


def check(days, initial_racks, daily_growth, cutoff, daily_fee, credit):
    """Count full-price days by solving the cutoff inequality for the day index."""
    last_full_price = (cutoff - initial_racks) // daily_growth
    full_price_days = min(days, max(0, last_full_price + 1))
    return days * daily_fee - (days - full_price_days) * credit
