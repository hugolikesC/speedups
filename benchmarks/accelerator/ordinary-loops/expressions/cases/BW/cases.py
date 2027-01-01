"""Check rounded generator sums on unevenly spaced and descending samples."""


def row_weights(n):
    return sum(2 * i + 1 for i in range(n))


def raster_rows(first, stop, stride, slope, offset, scale):
    return sum(
        (slope * column + offset) // scale
        for column in range(first, stop, stride)
    )


def seam_marks(last, width):
    """Weight each sampled position that ends a tile."""
    return sum(
        position ** 2
        for position in range(last, -9, -3)
        if position // width < (position + 1) // width
    )


def box_counts(first, stop, stride, capacity):
    return sum(
        (items - 1) // capacity + 1
        for items in range(first, stop, stride)
        if items > 0
    )


def reverse_readings(last, scale, offsets):
    """The newest correction belongs to the last measurement."""
    return sum(
        (tick - offsets.pop()) // scale
        for tick in range(last, 0, -2)
    )


def cases():
    for n in (0, 1, 17):
        yield row_weights, (n,), {}

    # The lowest visited column need not equal the stop or its neighbour.
    yield raster_rows, (16, -7, -5, 3, -8, 7), {}
    yield raster_rows, (-4, 17, 5, 3, -8, 7), {}
    yield raster_rows, (11, -8, -4, -2, 3), {"scale": 5}
    yield raster_rows, (-2, -25, -3, 5, 1, -4), {}
    yield raster_rows, (6, 5, -8, 1, -7, 3), {}
    yield raster_rows, (50, -100, -7, 3, -1, 2.0), {}
    yield raster_rows, (0, 0, 0, 1, 0, 0), {}
    yield raster_rows, (8, 1, 3, 2, 1, 0), {}
    yield raster_rows, (8, 1, -3, 2, 1, 0), {}

    # The sampled progression can hit every seam, no seam, or a subset.
    yield seam_marks, (14, 3), {}
    yield seam_marks, (15, 3), {}
    yield seam_marks, (24, 5), {}
    yield seam_marks, (-2, 4), {}
    yield seam_marks, (-9, 0), {}
    yield seam_marks, (-8, 0), {}

    # A nonempty range may still skip every division.
    yield box_counts, (15, -6, -4, 5), {}
    yield box_counts, (-8, 16, 4, 3), {}
    yield box_counts, (-9, 1, 3, 0), {}
    yield box_counts, (-9, 5, 3, 0), {}

    # Ordering matters even when addition itself can be reordered.
    yield reverse_readings, (7, 3, [0, 3, -1, 2]), {}
    yield reverse_readings, (6, 5), {"offsets": [5, 0, 3, 7]}
    yield reverse_readings, (5, 0, [1, 2, 3]), {}
    yield reverse_readings, (5, 2, [3, None, 1]), {}
    yield reverse_readings, (0, 0, []), {}
