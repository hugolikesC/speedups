"""Quote a gradient tile by summing changes between neighbouring pixels."""


def total(left, right, top, bottom, base, across, down):
    """Return the exact unrounded charge with a fixed number of operations.

    Relative to the leftmost pixel, the columns of a row contribute
    0 through width - 1 horizontal increments. Each row below the first
    adds another vertical increment to all width pixels. Both counts
    are triangular numbers, so the only divisions are exact.
    """
    width = right - left
    height = bottom - top
    if width <= 0 or height <= 0:
        return 0

    first_pixel = base + left * across + top * down
    column_steps = width * (width - 1) // 2
    first_row = width * first_pixel + column_steps * across
    row_steps = height * (height - 1) // 2
    return height * first_row + row_steps * width * down
