"""Progressively longer startup and shutdown windows of a machine trace."""


def example(n):
    """Return a trace of n eight-sample frames and its two endpoint reports."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("Expected 1 through 4096 frames")
    size = 8 * n
    width = min(256, size // 2)
    # Signed deviations settle after startup and fall again at shutdown.
    values = tuple(
        max(0, width - i) - max(0, width - (size - 1 - i)) + (17 * i % 11 - 5)
        for i in range(size)
    )
    requests = tuple(
        window
        for length in range(1, width + 1)
        for window in ((0, length), (size - length, size))
    )
    return values, requests
