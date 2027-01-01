"""Check when a generator binds an index and when it evaluates the next range."""


def ticket_roll(n):
    return sum(3 * i + 1 for i in range(n))


def rectangular_labels(rows, width):
    return sum(10 * row + col for row in range(rows) for col in range(width))


def sloping_labels(rows, width):
    return sum(10 * row + col for row in range(rows) for col in range(row, width, 2))


def staircase(height):
    # The inner range reads the outer i before the inner target replaces it.
    return sum(i + 1 for i in range(height) for i in range(i))


def repeated_strips(count, width):
    # Here the same name is reused, but the bounds are independent.
    return sum((i + 1) ** 2 for i in range(count) for i in range(width))


def shelf_rows(width, stop):
    # The first range reads the argument. The second sees the current row.
    return sum(slot + 1 for width in range(width, stop) for slot in range(width))


def remaining_panels(rows, height):
    return sum(sum(col - row for col in range(height, row, -1)) for row in range(rows))


def sample_columns(rows, width):
    return sum(row + col for row in range(rows) for col in range(0, width, row - 2))


def skip_flat_row(rows, width):
    return sum(
        row + col
        for row in range(rows)
        if row != 2
        for col in range(0, width, row - 2)
    )


def repeated_width(rows, width):
    # An inner target also shadows an argument in its own range expression.
    return sum(row + width for row in range(rows) for width in range(width))


def seat_blocks(rows, widths):
    return sum(1 for row in range(rows) for seat in range(widths.pop()))


def cases():
    yield ticket_roll, (0,), {}
    yield ticket_roll, (12,), {}
    yield rectangular_labels, (7, 4), {}
    yield rectangular_labels, (0, None), {}
    yield rectangular_labels, (1, None), {}
    yield sloping_labels, (7, 4), {}
    yield sloping_labels, (4,), {"width": 9}
    yield sloping_labels, (3, 0), {}
    yield staircase, (0,), {}
    yield staircase, (1,), {}
    yield staircase, (12,), {}
    yield repeated_strips, (4, 7), {}
    yield repeated_strips, (7, 4), {}
    yield repeated_strips, (6, 0), {}
    yield shelf_rows, (-2, 6), {}
    yield shelf_rows, (3, 8), {}
    yield shelf_rows, (5, 2), {}
    yield remaining_panels, (7, 3), {}
    yield remaining_panels, (4, 8), {}
    yield sample_columns, (2, -6), {}
    yield sample_columns, (3, -6), {}
    yield sample_columns, (3, 0), {}
    yield skip_flat_row, (7, 8), {}
    yield skip_flat_row, (3, -6), {}
    yield repeated_width, (0, 4), {}
    yield repeated_width, (1, 4), {}
    yield seat_blocks, (0, [3]), {}
    yield seat_blocks, (3, [9, 4, 0, 2]), {}
    yield seat_blocks, (3, [9, None, 0, 2]), {}
