"""Rolling telemetry totals within a motor speed band."""


def example(n):
    """Use eight packets of n samples and plot up to 1024 recent readings."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("Expected an integer from 1 through 4096")
    size = 8 * n
    points = min(n, 1024)
    # Use the same trailing history at every point, even for a short capture.
    width = min(512, size - points + 1)
    rows = tuple(
        (1500 + abs((i + 200) % 600 - 300), i % 97 - 48)
        for i in range(size)
    )
    requests = tuple(
        (end - width, end, 1600, 1700)
        for end in range(size - points + 1, size + 1)
    )
    return rows, requests
