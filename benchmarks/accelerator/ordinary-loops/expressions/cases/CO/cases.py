"""Check when generator sums divide, including empty and reversed ranges."""


def label_widths(n, start):
    return sum(start + 3 * i for i in range(n))


def bin_offsets(n, origin, spacing):
    return sum((i - origin) // spacing for i in range(n))


def sample_positions(start, stop, step, scale):
    return sum((2 * i - 7) // scale for i in range(start, stop, step))


def squared_positions(stop, pitch, unit):
    return sum(i * i for i in range(0, stop, pitch // unit))


def grid_offsets(rows, columns, stride, scale):
    return sum(
        (row - col) // scale
        for row in range(rows)
        for col in range(0, columns, stride)
    )


def late_blocks(n, cutoff, block):
    return sum((i - cutoff) // block for i in range(n) if i >= cutoff)


def storage_units(n, cutoff, block):
    return sum(i if i < cutoff else (i - cutoff) // block for i in range(n))


def shelf_cost(n, price, width):
    return sum(price * ((i + 1) // width) for i in range(n))


def unload(n, cartons, capacity):
    return sum(cartons.pop() // capacity for _ in range(n))


def cases():
    yield label_widths, (10, 4), {}
    yield label_widths, (0, 9), {}
    yield bin_offsets, (7, 2, 2), {}
    yield bin_offsets, (7, 2, -2), {}
    yield bin_offsets, (1, 0, 0), {}
    yield bin_offsets, (0, 3, 0), {}
    yield bin_offsets, (-5, 3, 0), {}

    # Separate a bad range step from a bad divisor in the body.
    yield sample_positions, (2, 2, 0, 0), {}
    yield sample_positions, (2, 2, 1, 0), {}
    yield sample_positions, (7, 0, 2, 0), {}
    yield sample_positions, (8, -1, -2, -3), {}
    yield sample_positions, (8, -1, -2, 0), {}
    yield sample_positions, (4, 12, None, 0), {}
    yield squared_positions, (0, 1, 0), {}
    yield squared_positions, (0, 1, 2), {}
    yield squared_positions, (0, 1, -2), {}
    yield squared_positions, (-5, 1, -2), {}

    # The inner range is built only after the first outer iteration starts.
    yield grid_offsets, (0, 7, 0, 0), {}
    yield grid_offsets, (1, 0, 0, 0), {}
    yield grid_offsets, (2, 0, 1, 0), {}
    yield grid_offsets, (1, 3, 1, 0), {}
    yield grid_offsets, (3, 5, 2, -2), {}
    yield grid_offsets, (0, 2, None, 0), {}
    yield grid_offsets, (3, 2, None, 0), {}

    # Filters and conditional charges can postpone or suppress division.
    yield late_blocks, (4, 4), {"block": 0}
    yield late_blocks, (5, 4), {"block": 0}
    yield late_blocks, (10, 3), {"block": -2}
    yield storage_units, (4, 4, 0), {}
    yield storage_units, (5, 4, 0), {}
    yield storage_units, (10, 3, -2), {}
    yield shelf_cost, (0, 0, 0), {}
    yield shelf_cost, (7, 0, 0), {}
    yield shelf_cost, (7, 0, -3), {}

    # Observe how much of the stack is consumed before an exception.
    yield unload, (0, [7, 5, 3], 0), {}
    yield unload, (2, [7, 5, 3], 0), {}
    yield unload, (2, [7, 5, 3], -2), {}
    yield unload, (1, [], 0), {}
