"""Rolling latency reviews at the start and end of a shift."""


def example(n):
    """One latency and signed load deviation per second."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("n must be an integer from 1 through 4096")
    size = 8 * n
    width = min(240, size // 4)
    steps = (n + 7) // 8
    rows = tuple((70 + (17 * t) % 61, (11 * t) % 19 - 9) for t in range(size))
    # The last window ends at the final sample. Each review advances by one.
    last_start = size - width - steps + 1
    requests = tuple(
        (start, start + width, 80, 120)
        for base in (0, last_start)
        for start in range(base, base + steps)
    )
    return rows, requests
