"""Hire cost in cents for a moving work platform fitting warehouse shelving.

Higher levels take longer to reach and incur a higher per-minute rental rate.
The contract caps the charge per visit. Reinforced shelves need a second
visit to fit braces. Very large level counts are arithmetic stress cases.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    setup = rng.randint(8, 18)
    climb = rng.randint(1, 3)
    basic = rng.randint(70, 125)
    premium = rng.randint(2, 6)
    minutes = ("+", setup, ("*", climb, "x"))
    per_minute = ("+", basic, ("*", premium, "x"))
    metered = ("*", minutes, per_minute)

    # Some quotes exactly match the cap. The extra cents are always less
    # than the increase for one more level, so both prices occur.
    level = rng.randint(2, min(24, n // 2))
    cap = (setup + climb * level) * (basic + premium * level)
    cap += rng.choice((0, 5, 10, 20))
    a = climb * premium
    b = setup * premium + climb * basic
    price = ("if", "<=", a, b, setup * basic - cap, metered, cap)

    # The reinforced block spans the switch from metered to capped hire.
    first = rng.randint(1, level - 1)
    last = rng.randint(n // 2 + 1, n - 2)
    visits = ("if", "<=", 1, -first - last, first * last, 2, 1)
    return n, ("*", visits, price)


def direct(n, expr):
    _, visits, price = expr
    _, _, _, slope, constant, reinforced, regular = visits
    gap = isqrt(slope * slope - 4 * constant)
    first, last = (-slope - gap) // 2, (-slope + gap) // 2
    metered, cap = price[5], price[6]
    _, minutes, per_minute = metered
    setup, climb = minutes[1], minutes[2][1]
    basic, premium = per_minute[1], per_minute[2][1]

    cents = 0
    for level in range(n):
        count = reinforced if first <= level <= last else regular
        duration = setup + level * climb
        rate = basic + level * premium
        cents += count * min(duration * rate, cap)
    return cents
