"""Maintenance charges for a floor scrubber hired across two sites."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    age = rng.randint(0, 9)
    base = rng.randint(45, 90)
    factor = rng.randint(1, 3)
    ceiling = rng.randint(600, 1200)
    local = rng.randint(375, 650)
    mobile = local + rng.randint(90, 240)

    used = ("+", "x", age)
    tariff = ("+", base, ("*", factor, ("*", used, used)))
    parts = ("if", "<", factor, 2 * factor * age,
             base + factor * age * age - ceiling, tariff, ceiling)

    # The first mobile inspection is included in the transfer charge.
    transfer = (n + 1) // 2
    service = ("if", "<", 0, 1, -transfer, local, mobile)
    credit = ("if", "==", 0, 1, -transfer, -mobile, 0)
    return n, ("+", parts, ("+", service, credit))


def direct(n, expr):
    """Charge each shift in cents and apply the transfer credit once."""
    _, parts, (_, service, credit) = expr
    tariff, ceiling = parts[5:]
    _, base, (_, factor, square) = tariff
    age = square[1][2]
    local, mobile = service[5:]
    transfer = -service[4]
    # Find the last shift priced strictly below the supplier ceiling.
    last = isqrt((ceiling - base - 1) // factor) - age
    total = credit[5] if -credit[4] < n else 0
    for x in range(n):
        total += local if x < transfer else mobile
        if x <= last:
            used = age + x
            total += base + factor * used * used
        else:
            total += ceiling
    return total
