"""Check which loop operations actually run before a return or an error."""


def mosaic_tiles(n):
    total = 0
    for i in range(n):
        total += 2 * i + 1
    return total


def sample_rates(n, durations, rejected):
    total = 0
    for i in range(n):
        try:
            rate = 600 // durations[i]
        except ZeroDivisionError:
            rejected.append(i)
        else:
            total += rate
    return total


def paint_budget(n, budget, ledger):
    total = 0
    for i in range(n):
        try:
            if total + 3 * i + 2 > budget:
                return total
            total += 3 * i + 2
        finally:
            ledger[i] = total
    return total


def split_dues(n, closing_day, members):
    total = 0
    for i in range(n):
        if i == closing_day:
            return i, total
        total += 120 // (members - i)
    return total


def storage_cost(n, free_days, block):
    total = 0
    for i in range(n):
        total += 4
        if i >= free_days:
            total += 1 + (i - free_days) // block
    return total


def pixel_offsets(n, width, step):
    total = 0
    for i in range(n):
        for j in range(0, width, step):
            total += i * width + j
    return total


def stock_count(n, entries):
    total = 0
    for i in range(n):
        try:
            total += int(entries[i])
        except ValueError:
            return None
    return total


def cases():
    yield mosaic_tiles, (0,), {}
    yield mosaic_tiles, (19,), {}
    yield sample_rates, (5, [2, 0, 3, 0, 4], []), {}
    yield sample_rates, (3, [0, 5, None], []), {}
    yield sample_rates, (2, [0, 5, None], []), {}
    yield paint_budget, (4, 7, [-1] * 4), {}
    yield paint_budget, (4, 7, [-1] * 3), {}
    # A failed ledger write can override the pending early return.
    yield paint_budget, (4, 7, [-1] * 2), {}
    yield paint_budget, (3, 15, [-1] * 3), {}
    yield split_dues, (5, 0, 0), {}
    yield split_dues, (5, 3, 3), {}
    yield split_dues, (5, 4, 3), {}
    yield split_dues, (3, 3, 3), {}
    yield storage_cost, (4, 4), {"block": 0}
    yield storage_cost, (5, 4), {"block": 0}
    yield storage_cost, (11, 4), {"block": 3}
    # An empty outer range leaves the inner step unevaluated.
    yield pixel_offsets, (0, 8, 0), {}
    yield pixel_offsets, (1, 8, 0), {}
    yield pixel_offsets, (0, 8, None), {}
    yield pixel_offsets, (1, 8, None), {}
    yield pixel_offsets, (3, 8, 2), {}
    yield stock_count, (3, ["4", "", None]), {}
    yield stock_count, (3, ["4", "7", None]), {}
    yield stock_count, (3, ["4", "7", "-2"]), {}
