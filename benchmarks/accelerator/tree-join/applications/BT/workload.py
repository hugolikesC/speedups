"""Store reconciliation records with separate payment and packing branches."""

from itertools import chain
from random import Random


def _payments(rng, baskets, capacity):
    for basket in range(baskets):
        tender = rng.randrange(5)
        yield 1, tender, basket, 1
        event = rng.randrange(10)
        if capacity >= 2 and event < 2:
            # A second tender can have the same type as the first.
            yield 1, rng.randrange(5), basket, 1
        elif capacity >= 2 and event == 2:
            yield 0, tender, basket, 0
        elif capacity >= 3 and event == 3:
            # Reverse the first capture and charge a replacement tender.
            yield -1, tender, basket, 2
            yield 1, rng.randrange(5), basket, 1


def _labels(rng, parcels, capacity):
    for parcel in range(parcels):
        carrier = rng.randrange(4)
        yield 1, 1, parcel, carrier
        event = rng.randrange(6)
        if capacity >= 2 and event < 2:
            yield 0, 0, parcel, carrier
        elif capacity >= 2 and event == 2:
            yield -1, 2, parcel, carrier


def generate(seed, n):
    """Return baskets, payment events, packed lines and label events as a tree."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 packed lines")
    rng = Random(seed)
    count = max(1, n // 4)
    stores = (count + 31) // 32
    capacity = n // count

    # Direction, basket, store, channel. A return reverses the unit sign.
    baskets = tuple(
        (-1 if rng.randrange(12) == 0 else 1, basket, rng.randrange(stores), rng.randrange(3))
        for basket in range(count)
    )
    payments = tuple(_payments(rng, count, capacity))

    # One parcel per basket, with occasional split shipments.
    owners = tuple(
        basket
        for basket in range(count)
        for _ in range(min(capacity, rng.choice((1, 1, 1, 2))))
    )
    parcels = len(owners)
    labels = tuple(_labels(rng, parcels, n // parcels))

    # Give every parcel one line, then distribute the remaining lines.
    assignments = chain(range(parcels), (rng.randrange(parcels) for _ in range(n - parcels)))
    products = max(12, count // 2)
    items = tuple(
        (rng.choice((1, 1, 1, 2)), parcel, rng.randrange(products), owners[parcel])
        for parcel in assignments
    )
    tables = (baskets, payments, items, labels)
    edges = ((0, 1, 2), (0, 1, 3), (2, 1, 2))
    return tables, edges, 2
