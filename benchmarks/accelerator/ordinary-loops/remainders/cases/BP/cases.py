"""Check carton fees for orders that change by a fixed number of units.

A full carton leaves no loose units. Rounding the carton count before
pricing it can differ from rounding a prorated price to whole cents.
Signed adjustments also expose truncation in place of floor division.
"""


# Charge only for units left after filling complete cartons.
def sleeves(n, first, step, size, cents):
    return sum((step * i + first) % size * cents for i in range(n))


# Bill each started carton plus one cent per loose unit.
def whole(n, first, step, size, cents):
    total = 0
    for i in range(n):
        total += (
            cents * ((step * i + first + size - 1) // size) + (step * i + first) % size
        )
    return total


# Apply the same loose fee but round only the price of the contents.
def prorated(n, first, step, size, cents):
    return sum(
        (cents * (step * i + first) + size - 1) // size + (step * i + first) % size
        for i in range(n)
    )


# Count cartons left after filling whole pallets.
def pallet(n, first, step, size, slots):
    return sum(((step * i + first + size - 1) // size) % slots for i in range(n))


# Only orders that fail the full-crate test need the second divisor.
def repack(n, first, step, crate, size):
    return sum(
        (step * i + first + size - 1) // size
        for i in range(n)
        if (step * i + first) % crate != 0
    )


def cases():
    """Include nonstandard widths and zero divisors in skipped expressions."""
    for n, first, step, size, cents in (
        (0, 4, 1, 0, 7),
        (1, 7, 1, 8, 11),
        (3, 7, 1, 8, 11),
        (17, 0, 5, 6, 7),
        (31, 45, -3, 8, 11),
        (64, -1, 4, 8, 5),
        (97, 3, 2, 1, 9),
        (12, 5, 3, -4, 7),
        (1, 1, 1, 0, 0),
        (9, 3, 1, 4.0, 5),
    ):
        for fn in (sleeves, whole, prorated):
            yield fn, (n, first, step, size, cents), {}
    for fn in (sleeves, whole, prorated):
        yield fn, (509, 2), {"step": 7, "size": 12, "cents": 17}

    yield pallet, (3, 23, 1, 6, 4), {}
    yield pallet, (65, 80, -2, 7, 3), {}
    yield pallet, (513, 0, 5, 9, 9), {}
    yield pallet, (4, 3, 2, 4, 0), {}
    yield repack, (0, 0, 1, 0, 0), {}
    yield repack, (64, 0, 6, 6, 0), {}
    yield repack, (2, 6, 1, 6, 0), {}
    yield repack, (8, 2, 4, 0, 3), {}
    yield repack, (99, 1, 4), {"crate": 8, "size": 3}
    yield repack, (120, 0, 3, 9, 4), {}
