"""Check that a zero divisor fails only when a loop actually divides by it."""


def seats_in_rows(n):
    total = 0
    for i in range(n):
        total += 5 + 2 * i
    return total


def bundle_fees(n, size, fee):
    total = 0
    for i in range(n):
        total += fee * (i // size)
    return total


def overtime_fees(n, included, block):
    total = 0
    for i in range(n):
        if i >= included:
            total += 25 * (1 + (i - included) // block)
    return total


def ticket_sales(n, reserved, tier):
    total = 0
    for i in range(n):
        if i < reserved:
            total += 7
        else:
            total += 10 + (i - reserved) // tier
    return total


def late_deliveries(n, period):
    total = 0
    for i in range(n):
        if i > 0 and i // period >= 1:
            total += 1
    return total


def bin_sections(first, stop, step, width):
    total = 0
    for i in range(first, stop, step):
        total += i // width
    return total


def tile_bands(rows, columns, width):
    total = 0
    for i in range(rows):
        for j in range(columns):
            total += (i + j) // width
    return total


def counted_batches(n, size, visits):
    total = 0
    for i in range(n):
        visits[0] += 1
        total += (i + 1) // size
    return total


def cases():
    yield seats_in_rows, (0,), {}
    yield seats_in_rows, (1,), {}
    yield seats_in_rows, (12,), {}
    yield bundle_fees, (-1, 0, 3), {}
    yield bundle_fees, (0, 0, 3), {}
    yield bundle_fees, (1, 0, 3), {}
    yield bundle_fees, (1, 0, 0), {}
    yield bundle_fees, (1, 2, 0), {}
    yield bundle_fees, (8, 3, 2), {}
    yield overtime_fees, (1, 1, 0), {}
    yield overtime_fees, (1, 0, 0), {}
    yield overtime_fees, (8, 8, 0), {}
    yield overtime_fees, (8, 7, 0), {}
    yield overtime_fees, (8, 2, 3), {}
    yield ticket_sales, (1,), {"reserved": 1, "tier": 0}
    yield ticket_sales, (1,), {"reserved": 0, "tier": 0}
    yield ticket_sales, (7, 7, 0), {}
    yield ticket_sales, (7, 6, 0), {}
    yield ticket_sales, (7, 2, 2), {}
    yield late_deliveries, (1, 0), {}
    yield late_deliveries, (2, 0), {}
    yield bin_sections, (4, 5, -1, 0), {}
    yield bin_sections, (4, 3, -1, 0), {}
    yield bin_sections, (4, 4, 0, 0), {}
    yield bin_sections, (-1, -2, -1, 2), {}
    yield tile_bands, (0, 1, 0), {}
    yield tile_bands, (1, 0, 0), {}
    yield tile_bands, (1, 1, 0), {}
    yield tile_bands, (1, 1, 1), {}
    yield counted_batches, (0, 0, [4]), {}
    yield counted_batches, (1, 0, [4]), {}
    yield counted_batches, (5, 2, [4]), {}
