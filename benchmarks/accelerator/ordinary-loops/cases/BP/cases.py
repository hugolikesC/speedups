"""Rounding before subtracting can preserve a boundary, a type or an error."""


def display_cells(n):
    total = 0
    for i in range(n):
        total += (2 * i + 1) * (i + 1)
    return total


def refunded_fees(n, offset, unit):
    total = 0
    for i in range(n):
        total += i + 2 * ((3 * i + offset) // unit) - 2 * ((3 * i + offset) // unit)
    return total


def residual_units(n, bias, pack):
    total = 0
    for i in range(n):
        total += 2 * i + bias - pack * ((2 * i + bias) // pack)
    return total


def tick_crossings(n, start, stride, period):
    total = 0
    for i in range(n):
        total += (i + 1) * (
            (stride * i + start) // period - (stride * i + start - 1) // period
        )
    return total


def alignment_error(n, rate, bias, width, shift):
    total = 0
    for i in range(n):
        a = (rate * i + bias) // width
        b = (2 * rate * i + 2 * bias + shift) // (2 * width)
        total += a * a - 2 * a * b + b * b
    return total


def opposite_readings(n, bias, unit):
    total = 0
    for i in range(n):
        total += (i + 1) * ((bias - 5 * i) // unit + (5 * i - bias) // unit)
    return total


def early_batches(n, bias, width):
    total = 0
    for i in range(n):
        if (3 * i + bias) // width < (3 * i - bias) // (width + 1):
            total += (3 * i + bias) // width
    return total


def reversed_postings(n, offset, visits):
    total = 0
    for i in range(n):
        visits[0] += 1
        total += (7 * i - 2) // (i + offset) - (7 * i - 2) // (i + offset)
    return total


def cases():
    yield display_cells, (0,), {}
    yield display_cells, (11,), {}
    yield refunded_fees, (8, -7, 4), {}
    yield refunded_fees, (8, 7, -4), {}
    yield refunded_fees, (1, -1, 2.0), {}
    yield refunded_fees, (0, -1, 0), {}
    yield refunded_fees, (1, -1, 0), {}
    yield refunded_fees, (3, -2, None), {}
    yield residual_units, (15, -13, 6), {}
    yield residual_units, (15, -13, -6), {}
    yield residual_units, (15, 13, 1), {}
    yield residual_units, (1, 0, 0), {}
    yield tick_crossings, (21, -9, 3, 6), {}
    yield tick_crossings, (21, -8, 3, 6), {}
    yield tick_crossings, (19, 10, -3, 4), {}
    yield tick_crossings, (19, 10, -3, -4), {}
    yield tick_crossings, (7, 0, 0, 1), {}
    yield alignment_error, (23, 7, -16, 5, 0), {}
    yield alignment_error, (23, 7, -16, 5, -1), {}
    yield alignment_error, (23, 7, -16, 5, 1), {}
    yield alignment_error, (23, -7, 16, -5, 1), {}
    yield alignment_error, (23, -7, 16, 5, -11), {}
    yield opposite_readings, (13, -5, 5), {}
    yield opposite_readings, (13, -4, 5), {}
    yield opposite_readings, (17, 8, -6), {}
    yield early_batches, (25, -4, 3), {}
    yield early_batches, (25, 4, -3), {}
    yield early_batches, (0, -1, -1), {}
    yield early_batches, (1, -1, -1), {}
    yield reversed_postings, (9, -4, [0]), {}
    yield reversed_postings, (4, -4, [1]), {}
    yield reversed_postings, (9, 1, [0]), {}
