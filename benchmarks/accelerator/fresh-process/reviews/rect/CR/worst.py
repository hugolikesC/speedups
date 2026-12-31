"""Cumulative brightness and error reports for three calibration strips."""


def example(n):
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("n must be an integer from 1 to 4096")
    length = 8 * n
    width = min(128, length // 3)
    starts = (0, (length - width) // 2, length - width)

    # The scan includes three grey ramps among ordinary image pixels.
    rows = [((i // 8) % 256, 0) for i in range(length)]
    for start, bias in zip(starts, (-2, 0, 2)):
        for j in range(width):
            reference = (256 * j + 128) // width
            reading = reference + bias + j % 3 - 1
            measured = min(255, max(0, reading))
            rows[start + j] = (measured, measured - reference)

    # For each possible brightness, count pixels no brighter than it
    # and sum their signed deviations from the reference.
    requests = tuple(
        (start, start + width, 0, level + 1)
        for start in starts
        for level in range(256)
    )
    return tuple(rows), requests
