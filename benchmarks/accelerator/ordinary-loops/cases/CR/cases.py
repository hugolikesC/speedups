"""Checks for rounded counts, conditional charges and deferred errors."""


def rack_capacity(n):
    total = 0
    for i in range(n):
        total += (i + 1) * (i + 2)
    return total


def stock_fees(n, opening, delivery, pack):
    # Demand dips midway through the shift. Only full packs count.
    total = 0
    for i in range(n):
        if (opening + delivery * i) // pack < (i - 4) ** 2 + 2:
            total += 9 + i
        else:
            total += 1
    return total


def aligned_slots(n, lead, width):
    # Timestamps before the reference time belong to negative slots.
    total = 0
    for i in range(n):
        if i - 2 == (3 * i - lead) // width:
            total += (3 * i - lead) // width
    return total


def overtime(n, regular, block, workers):
    total = 0
    for i in range(n):
        if i < regular:
            total += 1
        else:
            if (i - regular) // block < 2:
                total += 3
            else:
                total += 3 + (i - regular) // workers
    return total


def dispatch_fees(n, offset, warnings, rate):
    # Record each one-slot shortfall before charging for it.
    total = 0
    for i in range(n):
        slot = (offset + 5 * i) // 3
        if slot < 2 * i:
            if slot == 2 * i - 1:
                warnings.append(i)
                total += rate
            else:
                total += 7
    return total


def cases():
    yield rack_capacity, (0,), {}
    yield rack_capacity, (18,), {}
    yield rack_capacity, (), {"n": 4}

    # Moving the opening balance by one can change a single comparison.
    yield stock_fees, (9, 7, 1, 6), {}
    yield stock_fees, (9, 8, 1, 6), {}
    yield stock_fees, (11, 14, 1), {"pack": 4}
    yield stock_fees, (10, 34, -3, 5), {}
    yield stock_fees, (0, 5, 1, 0), {}
    yield stock_fees, (1, 5, 1, 0), {}

    yield aligned_slots, (6, 5, 3), {}
    yield aligned_slots, (6, 6, 3), {}
    yield aligned_slots, (6, 7, 3), {}
    yield aligned_slots, (6, 5), {"width": 3.0}
    yield aligned_slots, (9, 12, -2), {}

    # Cross each branch boundary with a zero divisor in the next tier.
    yield overtime, (4, 4, 0, 0), {}
    yield overtime, (5, 4, 0, 0), {}
    yield overtime, (10, 4, 3, 0), {}
    yield overtime, (11, 4, 3, 0), {}
    yield overtime, (25, 4, 3), {"workers": 2}

    yield dispatch_fees, (10, 2, [], 3), {}
    yield dispatch_fees, (8, -1, [12]), {"rate": 1.5}
    yield dispatch_fees, (3, 2, [], None), {}
    yield dispatch_fees, (4, 2), {"warnings": [6], "rate": None}
