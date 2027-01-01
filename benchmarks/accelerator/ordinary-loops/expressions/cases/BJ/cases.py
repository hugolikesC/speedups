"""Generator sums where a loop target shadows a function parameter."""


def weekly_fees(weeks, base, increase):
    return sum(base + week * increase for week in range(weeks))


def tile_areas(side):
    # The range uses the argument. Each square uses the current side.
    return sum(side ** 2 for side in range(1, side + 1))


def meter_marks(start, stop, step=1):
    return sum(step for step in range(start, stop, step))


def full_boxes(items, first, size):
    return sum(items // size for size in range(first, size))


def shelf_labels(first, stop, width):
    # The inner target also names the starting shelf in the outer range.
    return sum(
        100 * shelf + first
        for shelf in range(first, stop)
        for first in range(width)
    )


def spans(left, right):
    # Both arguments set the outer bounds before either target is assigned.
    return sum(right - left for right in range(left, right) for left in range(right))


def seat_numbers(row, seat):
    # The inner range reads its own unbound target if any row is visited.
    return sum(100 * row + seat for row in range(row) for seat in range(seat))


def suffix_totals(index, end):
    # The second range starts at the current outer index.
    return sum(index for index in range(index) for index in range(index, end))


def grouped_prices(units, limit):
    # The filter can prevent the unbound inner range from being reached.
    return sum(
        units * limit
        for units in range(units) if units > 0
        for limit in range(limit)
    )


def weighted_readings(count, samples):
    return sum(count * samples.pop() for count in range(count, 0, -1))


def subtotal(sum, count):
    # The call itself resolves to the argument even when the range is empty.
    return sum(sum for sum in range(count))


def cases():
    yield weekly_fees, (17, 35, 4), {}
    yield weekly_fees, (0, 19, -1), {}
    yield tile_areas, (23,), {}
    yield tile_areas, (), {"side": 0}
    yield meter_marks, (3, 15), {}
    yield meter_marks, (14, -2), {"step": -3}
    yield meter_marks, (0, 0, 0), {}
    yield full_boxes, (42, 1, 6), {}
    yield full_boxes, (42, -2, 2), {}
    yield full_boxes, (42, 1, 0), {}
    yield shelf_labels, (4, 9, 3), {}
    yield shelf_labels, (2, 5), {"width": 0}
    yield spans, (2, 6), {}
    yield spans, (-1,), {"right": 3}
    yield seat_numbers, (0, 8), {}
    yield seat_numbers, (3, 0), {}
    yield seat_numbers, (), {"row": 2, "seat": 5}
    yield suffix_totals, (7, 4), {}
    yield suffix_totals, (5, 10), {}
    yield grouped_prices, (1, 4), {}
    yield grouped_prices, (2, 4), {}
    yield weighted_readings, (3, [8, 3, 2, 4]), {}
    yield weighted_readings, (3,), {"samples": [1, None, 5]}
    yield weighted_readings, (0, [7]), {}
    yield subtotal, (11, 4), {}
    yield subtotal, (), {"sum": 0, "count": 0}
