"""Window boundaries and arithmetic that only some iterations should reach."""


def square_beds(n):
    total = 0
    for i in range(n):
        total += (i + 2) ** 2
    return total


def loading_window(n, first, stop):
    total = 0
    for i in range(n):
        if first <= i < stop:
            total += 2 * i + 1
    return total


def pallet_slots(n, first, stock, pack):
    total = 0
    for i in range(n):
        if first <= i < stock // pack:
            total += i + 1
    return total


def trial_runs(n, minimum, supply):
    total = 0
    for i in range(n):
        if i >= minimum and supply // i >= 3:
            total += i
    return total


def pass_days(n, free_days, block):
    total = 0
    for i in range(n):
        if i < free_days or (i - free_days) // block < 2:
            total += 1
    return total


def freight_bill(n, included, extra_rate):
    total = 0
    for i in range(n):
        if i < included:
            total += 2
        else:
            total += extra_rate * (i - included + 1)
    return total


def inspect_stack(n, counts, unit_weight):
    total = 0
    for i in range(n):
        # Take one box off the stack, even when the weight check is skipped.
        if 1 <= counts.pop() <= 60 // unit_weight:
            total += 1
    return total


def crate_fees(n, loose, crate_size):
    total = 0
    for i in range(n):
        if i >= loose:
            total += 1 + (i - loose) // crate_size
    return total


def cases():
    yield square_beds, (0,), {}
    yield square_beds, (5,), {}
    yield loading_window, (8, 2, 6), {}
    yield loading_window, (8, 6, 6), {}
    yield loading_window, (8, 6, 2), {}
    yield loading_window, (4, -2, 1), {}

    yield pallet_slots, (5, 5, 12, 0), {}
    yield pallet_slots, (6, 5, 12, 0), {}
    yield pallet_slots, (7, 2, 17, 3), {}
    yield trial_runs, (6, 1, 12), {}
    yield trial_runs, (6, 0, 12), {}
    yield trial_runs, (0, 0, 12), {}

    yield pass_days, (5, 5, 0), {}
    yield pass_days, (6, 5, 0), {}
    yield pass_days, (9, 2, 3), {}
    yield freight_bill, (3, 3, None), {}
    yield freight_bill, (4, 3, None), {}
    yield freight_bill, (6, 3, 5), {}

    yield inspect_stack, (3, [7, 6, 1, 0], 10), {}
    yield inspect_stack, (2, [5, 0, 0], 0), {}
    yield inspect_stack, (3, [9, 1, 0, 0], 0), {}
    yield inspect_stack, (0, [], 0), {}
    yield crate_fees, (6, 6, 0), {}
    yield crate_fees, (7, 6, 0), {}
    yield crate_fees, (9, 2, 3), {}
