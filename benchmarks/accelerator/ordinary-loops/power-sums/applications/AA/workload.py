"""Value an inventory of bulk copper lots at their purchase prices.

The lot number on each scale ticket gives its net weight in milligrams.
The ledger covers consecutive weights, with the quoted cents per kilogram
rising by a fixed amount from one lot to the next. One kilogram contains
a million milligrams, so the total is in millionths of a cent before rounding.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_lot = rng.randint(100_000_000, 8_000_000_000)
    opening_cents = rng.randint(450, 1100)
    increase = rng.randint(1, 5)
    return first_lot, first_lot + n, opening_cents, increase


def total(first_lot, stop, opening_cents, increase):
    value = 0
    for lot in range(first_lot, stop):
        price = opening_cents + (lot - first_lot) * increase
        value += lot * price
    return value


def check(first_lot, stop, opening_cents, increase):
    """Expand the cost by lot offset and sum its constant, linear and square terms."""
    count = stop - first_lot
    offsets = count * (count - 1) // 2
    squares = count * (count - 1) * (2 * count - 1) // 6
    return (
        count * first_lot * opening_cents
        + (opening_cents + first_lot * increase) * offsets
        + increase * squares
    )
