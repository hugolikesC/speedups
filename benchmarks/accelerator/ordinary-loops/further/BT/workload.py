"""Budget the rent in cents for a chain's flagship store.

The lease charges the higher of a daily minimum and a quote that rises by
a fixed number of cents per day. Day zero is the date of the original quote.
Negative offsets cover dates before that quote.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    quoted_cents = rng.randint(820000, 975000)
    daily_rise = rng.randint(1, 2)
    review_day = rng.randint(30, 365)
    minimum = quoted_cents + daily_rise * review_day + rng.randrange(daily_rise)
    # Place the review inside the budget window without changing the lease.
    first_day = review_day - n * rng.randint(32, 39) // 100
    return first_day, first_day + n, quoted_cents, daily_rise, minimum


def total(first_day, stop_day, quoted_cents, daily_rise, minimum):
    rent = 0
    for day in range(first_day, stop_day):
        adjustment = day * daily_rise
        daily_quote = quoted_cents + adjustment
        if daily_quote > minimum:
            rent += daily_quote
        else:
            rent += minimum
    return rent


def check(first_day, stop_day, quoted_cents, daily_rise, minimum):
    # Find the first day strictly above the minimum, then pair the first
    # and last rents in the rising part to get its arithmetic mean.
    crossover = (minimum - quoted_cents) // daily_rise + 1
    split = min(stop_day, max(first_day, crossover))
    fixed_cost = (split - first_day) * minimum
    first_quote = quoted_cents + daily_rise * split
    last_quote = quoted_cents + daily_rise * (stop_day - 1)
    return fixed_cost + (stop_day - split) * (first_quote + last_quote) // 2
