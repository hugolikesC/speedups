"""Plot cumulative readings across the final minute of a sensor archive."""


def example(n):
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("Expected 1 to 4096 seconds")
    size = 8 * n
    # Signed pressure deviations with a triangular cycle and a smaller ripple.
    values = tuple(
        97 * (abs((i + 2) % 24 - 12) - 6) + (11 * i % 37 - 18)
        for i in range(size)
    )
    start = max(0, size - 60 * 8)
    # Include the empty state before the first plotted reading.
    requests = tuple((start, stop) for stop in range(start, size + 1))
    return values, requests
