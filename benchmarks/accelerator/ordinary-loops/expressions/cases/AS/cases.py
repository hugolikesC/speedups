"""Check running counts against the order and spacing of range visits."""


def shift_total(n, opening, arrivals):
    total = 0
    count = opening
    for _ in range(n):
        count += arrivals
        total += count
    return total


def ticket_sales(first, stop, stride, opening, increase=1):
    # Sell the current allocation at each price before increasing it.
    total = 0
    count = opening
    for price in range(first, stop, stride):
        total += price * count
        count += increase
    return total


def tracking_error(first, stop, stride, initial, drop):
    # Advance the reference count before comparing it with each reading.
    total = 0
    count = initial
    for reading in range(first, stop, stride):
        count -= drop
        total += (reading - count) ** 2
    return total


def alignment_error(first, stop, stride, origin):
    # The same signed step advances both clocks.
    total = 0
    counter = origin
    for tick in range(first, stop, stride):
        total += (tick - counter) ** 2
        counter += stride
    return total


def drift(first, stop, stride, initial, adjustment):
    # The original stride sets the sample positions once. The increment
    # applied to the counter changes, even if it passes through zero.
    total = 0
    count = initial
    for sample in range(first, stop, stride):
        count += stride
        total += sample * count
        stride += adjustment
    return total


def split_loads(first, stop, stride, crew, log):
    # Record every attempted split, including one with no workers left.
    total = 0
    workers = crew
    for load in range(first, stop, stride):
        log.append((load, workers))
        total += load // workers
        workers -= 1
    return total


def cases():
    for n in (0, 1, 17, 257):
        yield shift_total, (n, 5, 3), {}

    # Some pairs traverse exactly the same prices in reverse. Others
    # stop on a stride boundary, overshoot it or make no visits at all.
    for bounds in (
        (22, 1, -5), (2, 23, 5),
        (22, 2, -5), (7, 27, 5),
        (9, -12, -4), (-11, 10, 4),
        (515, 0, -2), (1, 516, 2),
        (6, 4, -7), (4, 6, 7),
        (2, 22, -5), (22, 2, 5), (9, 9, -3),
        (22, 2, 0), (2, 22, 0), (9, 9, 0),
    ):
        yield ticket_sales, (*bounds, 7), {"increase": 3}
        yield tracking_error, (*bounds, 19, 2), {}

    yield ticket_sales, (32, 1, -4, 15), {"increase": -1}
    yield ticket_sales, (32, 1, -4, 2.5), {}
    yield ticket_sales, (32, 1, -4.0, 15), {}
    yield tracking_error, (1, 1, 0), {"initial": 3, "drop": 0}
    yield alignment_error, (30, 0, -4, 30), {}
    yield alignment_error, (2, 32, 4, 1), {}
    yield alignment_error, (10, -11, -3, 4), {}
    yield drift, (29, 0, -3, 8, 1), {}
    yield drift, (2, 30, 3, 8, -1), {}
    for bounds in ((24, 2, -4), (4, 25, 4), (4, 25, -4), (4, 4, 0)):
        for crew in (2, 6):
            yield split_loads, (*bounds, crew), {"log": []}
