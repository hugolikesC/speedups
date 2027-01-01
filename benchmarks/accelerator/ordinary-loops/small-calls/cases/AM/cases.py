"""A small unit price can accompany a long run hidden behind local names.
Copying an integer preserves the old bound when its source is reassigned.
Conversely, large prices or high starting indices can mean very few visits.
"""


def copied_batch(weight):
    batch_size = 4096
    received = batch_size
    accepted = received
    billable = accepted
    total = 0
    for row in range(billable):
        total += (row + 1) * weight
    return total


def literal_batch(weight):
    total = 0
    for row in range(4096):
        total += (row + 1) * weight
    return total


def run(weight, /, n=385):
    return sum((row + 1) * weight for row in range(n))


def saved_count(weight, *, offset=3):
    count = 640
    rows = count
    stop = rows
    count = offset
    total = 0
    for row in range(stop):
        total += (count + row) * weight
    return total


def final_rows(weight):
    end = 1_000_000_000_000
    limit = end
    stop = limit
    start = 999_999_999_997
    total = 0
    for row in range(start, stop):
        total += (stop - row) * weight
    return total


def trays(n, weight):
    total = 0
    for tray in range(n):
        for slot in range(24):
            total += (tray + slot + 1) * weight
    return total


def cases():
    return [
        (copied_batch, (2,), {}),
        (copied_batch, (), {"weight": 0}),
        (copied_batch, (None,), {}),
        (literal_batch, (2,), {}),
        (run, (1,), {}),
        (run, (-2, 383), {}),
        (run, (1,), {"n": 384}),
        (run, (1, 385), {}),
        (run, (10**12, 3), {}),
        (run, (None,), {"n": 0}),
        (run, (), {"weight": 8}),
        (run, (1, 385.0), {}),
        (saved_count, (2,), {}),
        (saved_count, (2,), {"offset": 0}),
        (saved_count, (1,), {"offset": 10**12}),
        (final_rows, (2,), {}),
        (final_rows, (10**12,), {}),
        (trays, (15, 1), {}),
        (trays, (16, 1), {}),
        (trays, (17, 1), {}),
    ]
