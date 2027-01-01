"""Price a sequence of releases from a synthetic staged supply order.

At stage zero the order sets a unit price in cents and a quantity in
units. Both increase by fixed amounts at every stage. A buyer takes a
release every one, two or three stages. Each release uses its absolute
stage number to set both price and quantity. The total is in cents.
The distant case extends the same schedule to much later stages.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    start = rng.randint(1, 4)
    if distant:
        start += 10**10
    stride = rng.randint(1, 3)
    stop = start + n * stride
    price = rng.randint(1, 5)
    price_rise = rng.randint(1, 5)
    units = rng.randint(1, 5)
    unit_rise = rng.randint(1, 5)
    return start, stop, stride, price, price_rise, units, unit_rise


def total(start, stop, stride, price, price_rise, units, unit_rise):
    return sum(
        (price + stage * price_rise) * (units + stage * unit_rise)
        for stage in range(start, stop, stride)
    )


def check(start, stop, stride, price, price_rise, units, unit_rise):
    """Sum the expanded product using the buyer's release numbers from zero."""
    n = len(range(start, stop, stride))
    p = price + start * price_rise
    q = units + start * unit_rise
    dp = stride * price_rise
    dq = stride * unit_rise
    # Release k costs (p + k*dp) * (q + k*dq) cents.
    linear = n * (n - 1) // 2
    squares = n * (n - 1) * (2 * n - 1) // 6
    return n * p * q + linear * (p * dq + q * dp) + squares * dp * dq
