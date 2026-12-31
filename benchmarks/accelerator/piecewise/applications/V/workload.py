"""Electricity bill in cents for an outdoor exhibition, one night at a time."""

from math import isqrt
from random import Random


def _schedule(seed, n):
    rng = Random(seed)
    bank_kw = rng.randint(1, 3)
    banks = rng.randint(4, 12)
    hours = rng.randint(4, 6)
    festival_hours = hours + rng.randint(1, 3)
    rate = rng.randint(11, 19)
    winter_rate = rate + rng.randint(4, 12)
    last = max(0, n - 1)
    festival = (last * rng.randint(22, 30) // 100,
                last * rng.randint(45, 55) // 100)
    winter = (last * rng.randint(34, 43) // 100,
              last * rng.randint(68, 80) // 100)
    return bank_kw, banks, hours, festival_hours, rate, winter_rate, festival, winter


def generate(seed, n):
    kw, count, normal, extended, base, peak, festival, winter = _schedule(seed, n)
    active = ("if", "<", 0, 1, 1 - count, ("+", "x", 1), count)
    # Between two inclusive dates the product of the two differences is <= 0.
    f, g = festival
    hours = ("if", ">", 1, -f - g, f * g, normal, extended)
    a, b = winter
    rate = ("if", "<=", 1, -a - b, a * b, peak, base)
    return n, ("*", ("*", kw, active), ("*", hours, rate))


def _dates(node):
    # Each date window in this schema has two integral endpoints, possibly equal.
    total, product = -node[3], node[4]
    width = isqrt(total * total - 4 * product)
    return (total - width) // 2, (total + width) // 2


def direct(n, expr):
    _, (_, kw, active), (_, hours, rate) = expr
    ramp_end, first, count = -active[4], active[5][2], active[6]
    f, g = _dates(hours)
    a, b = _dates(rate)
    normal, extended = hours[5:]
    peak, base = rate[5:]
    total = 0
    for x in range(n):
        banks = x + first if x < ramp_end else count
        duration = extended if f <= x <= g else normal
        cents = peak if a <= x <= b else base
        total += kw * banks * duration * cents
    return total
