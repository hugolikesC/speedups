"""Compare the startup and shutdown of a motor sampled eight times a second."""


def example(n):
    """Return a recording of n seconds and paired windows up to 32 seconds."""
    size = 8 * n
    wave = (0, 3, 6, 4, 0, -4, -6, -3)
    values = tuple(
        wave[i % 8] + max(0, 48 - i) - max(0, 48 - (size - 1 - i))
        for i in range(size)
    )
    width = min(32 * 8, size // 2)
    requests = tuple(
        interval
        for k in range(1, width + 1)
        for interval in ((0, k), (size - k, size))
    )
    return values, requests
