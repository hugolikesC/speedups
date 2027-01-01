"""Bill a continuous workstation rental with one promotional price window.

The rental covers n consecutive minutes beginning at minute start. The
promotion uses the same minute counter and includes promo_start but excludes
promo_stop. Prices are in cents per minute. The result is the total in
cents, with no minimum charge or daily repetition.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = rng.randint(1440, 100000)
    promo_start = start + rng.randint(-90, n + 30)
    promo_stop = promo_start + rng.randint(15, 180)
    basic = rng.randint(5, 30)
    reduced = rng.randint(1, basic - 1)
    return n, start, promo_start, promo_stop, basic, reduced


def total(n, start, promo_start, promo_stop, basic, reduced):
    # Only the intersection of the two intervals earns a discount.
    overlap = min(start + n, promo_stop) - max(start, promo_start)
    return n * basic - max(0, overlap) * (basic - reduced)


def check(n, start, promo_start, promo_stop, basic, reduced):
    return sum(reduced if promo_start <= minute < promo_stop else basic
               for minute in range(start, start + n))
