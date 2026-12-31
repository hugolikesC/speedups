"""Overlapping weekly power reports during a gradual thaw."""


def example(n):
    """Sample eight days at n readings per day and slide a seven-day report."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("expected an integer from 1 through 4096")

    rows = []
    for day in range(8):
        for tick in range(n):
            phase = 96 * tick // n
            daylight = 48 - abs(phase - 48)
            # Temperature in tenths of a degree and net power in watts.
            # Rooftop generation can turn net consumption negative.
            temperature = daylight - 27 + day
            watts = 640 - 28 * daylight + (17 * tick + 13 * day) % 101
            rows.append((temperature, watts))

    # Keep both endpoints when thinning the updates to the request budget.
    updates = min(n, 1023)
    starts = (j * n // updates for j in range(updates + 1))
    requests = tuple((s, s + 7 * n, -20, 20) for s in starts)
    return tuple(rows), requests
