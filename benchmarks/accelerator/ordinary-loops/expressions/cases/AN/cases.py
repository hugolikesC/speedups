"""A flat fee can still require a division, unless its branch is skipped."""


def ribbon_length(n, first, increase):
    total = 0
    length = first
    for _ in range(n):
        total += length
        length += increase
    return total


def packing_days(days, first_order, growth, box_size):
    # The packing calculation still runs when billing is flat per day.
    total = 0
    order = first_order
    for _ in range(days):
        _full_boxes = order // box_size
        total += 25
        order += growth
    return total


def print_fees(page_limit, sheet_size, sheet_rate=0):
    # A waived sheet charge still requires evaluating its quantity.
    return sum(8 + sheet_rate * (pages // sheet_size) for pages in range(1, page_limit))


def rental_fees(days, trial, block, premium=0):
    # The block calculation starts only when the trial ends.
    return sum(5 if day < trial else 5 + premium * ((day - trial) // block)
               for day in range(days))


def freight_fees(days, initial, growth, allowance, pallet_size, surcharge):
    total = 0
    crates = initial
    for _ in range(days):
        crates += growth
        if crates > allowance:
            total += 40 + surcharge * ((crates - allowance) // pallet_size)
        else:
            total += 40
    return total


def crew_shifts(days, workers, departures, log):
    # A failed allocation leaves its staffing entry in the log.
    total = 0
    present = workers
    for _ in range(days):
        log.append(present)
        _items_per_worker = 120 // present
        total += 10
        present -= departures
    return total


def cases():
    yield ribbon_length, (0, 8, 3), {}
    yield ribbon_length, (91, 7), {"increase": 2}
    yield packing_days, (0, 18, 4, 0), {}
    yield packing_days, (1, 18, 4, 0), {}
    yield packing_days, (26, 18, 4, 6), {}
    yield packing_days, (9, 12, 1), {"box_size": None}
    yield print_fees, (1, 0), {}
    yield print_fees, (2, 0), {}
    yield print_fees, (33, 4.0), {}
    yield print_fees, (27, 4), {"sheet_rate": 3}
    yield rental_fees, (10, 10, 0), {}
    yield rental_fees, (11, 10, 0), {}
    yield rental_fees, (12, 14, None), {"premium": 3}
    yield rental_fees, (27, 3, 7), {"premium": 2}
    yield freight_fees, (5, 10, 2, 20, 0, 0), {}
    yield freight_fees, (6, 10, 2, 20, 0, 0), {}
    yield freight_fees, (17, 10, 2, 20, 4, 6), {}
    yield crew_shifts, (3, 6, 2, []), {}
    yield crew_shifts, (4, 6, 2, []), {}
    yield crew_shifts, (4, 7, 2), {"log": []}
