"""Running totals where a skipped reading may also skip the meter update."""


def reference_meter(n, opening, step):
    total = 0
    reading = opening
    for i in range(n):
        reading += step
        total += reading
    return total


def snapshot_meter(n, opening, step):
    total = 0
    reading = opening
    for i in range(n):
        total += reading
        reading = step + reading
    return total


def paused_meter(n, opening, step, pause):
    total = 0
    reading = opening
    for i in range(n):
        if i == pause:
            continue
        reading = reading + step
        total += reading
    return total


def missing_sample(n, opening, step, missing):
    total = 0
    reading = opening
    for i in range(n):
        reading = reading + step
        if i == missing:
            continue
        total += reading
    return total


def stock_balance(n, opening, shipment):
    total = 0
    stock = opening
    for i in range(n):
        stock = stock - shipment
        if stock < 0:
            break
        total += stock
    return total


def inspected_lots(n, opening, step, stop, size, log):
    total = 0
    units = opening
    for i in range(n):
        if i == stop:
            break
        units = units + step
        log.append(units)
        total += units // size
    return total


def queued_items(n, initial, arrivals):
    total = 0
    queue = initial
    for i in range(n):
        queue = queue + arrivals
        total += len(queue)
    return total


def cases():
    yield reference_meter, (0, 5, 3), {}
    yield reference_meter, (9, 5, 3), {}
    yield reference_meter, (12, 7, -2), {}
    yield snapshot_meter, (1, 5, 3), {}
    yield snapshot_meter, (9, 5, 3), {}
    yield snapshot_meter, (12, 7, -2), {}
    for sample in (0, 3, 8, 9):
        yield paused_meter, (9, 5, 3, sample), {}
        yield missing_sample, (9, 5, 3, sample), {}
    yield paused_meter, (1, 2, None), {"pause": 0}
    yield missing_sample, (1, 2, None), {"missing": 0}
    yield stock_balance, (8, 2, 3), {}
    yield stock_balance, (8, 12, 3), {}
    yield stock_balance, (8, 23, 3), {}
    yield stock_balance, (8, 30, 3), {}
    yield inspected_lots, (7, 1, 4, 0, 0, []), {}
    yield inspected_lots, (7, 1, 4, 1, 0, []), {}
    yield inspected_lots, (7, 1, 4, 3, 5, []), {}
    yield inspected_lots, (7, 1, 4, 7, 5, []), {}
    yield queued_items, (3, [1], [2, 3]), {}
    yield queued_items, (1, [], [4]), {}
