"""One report per second over eight channels of signed sensor readings."""


def example(n):
    """Export n readings per channel at four ticks per second."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("expected 1 through 4096 ticks")
    rows = tuple(
        (tick // 4, (11 * channel + 7 * tick) % 43 - 21)
        for channel in range(8)
        for tick in range(n)
    )
    requests = tuple(
        (0, len(rows), second, second + 1)
        for second in range((n + 3) // 4)
    )
    return rows, requests
