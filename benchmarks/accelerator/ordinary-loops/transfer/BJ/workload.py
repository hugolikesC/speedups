"""Invoice a label printing contract in cents.

The printer charges $65 once for the artwork, even if production is
cancelled. Each successive lot contains one more label than the previous
lot. The printer bills the larger of a lot minimum and the price of its
labels. The buyer needs the total for the full production schedule.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_size = 100 * rng.randint(5, 50)
    label_cents = rng.randint(1, 3)
    # Negotiate the minimum near the lower quarter of the scheduled
    # lot sizes. It need not be an exact multiple of the unit price.
    reference_size = first_size + n * rng.randint(20, 29) // 100
    minimum_cents = min(900_000, reference_size * label_cents + rng.randrange(label_cents))
    return n, first_size, label_cents, minimum_cents


def total(n, first_size, label_cents, minimum_cents):
    invoice = 6500
    for i in range(n):
        if (first_size + i) * label_cents <= minimum_cents:
            invoice += minimum_cents
        else:
            invoice += (first_size + i) * label_cents
    return invoice


def check(n, first_size, label_cents, minimum_cents):
    # Begin with unit pricing for every label. Minimum charges add a
    # decreasing sequence of shortfalls to the first few lots.
    labels = n * first_size + n * (n - 1) // 2
    gap = minimum_cents - first_size * label_cents
    affected = min(n, max(0, (gap + label_cents - 1) // label_cents))
    adjustment = affected * gap - label_cents * affected * (affected - 1) // 2
    return 6500 + labels * label_cents + adjustment
