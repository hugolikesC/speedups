"""Compare rolling electricity demand reports at both ends of an archive."""


def example(n):
    """Return quarter-hour readings and fixed-band rolling reports."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("n must be an integer from 1 through 4096")
    size = 8 * n
    rows = []
    for i in range(size):
        day, slot = divmod(i, 96)
        load = 350 + 10 * min(slot, 96 - slot) + (day * 17) % 41
        forecast = 600 if day % 7 < 5 else 550
        rows.append((load, load - forecast))

    # Short histories use at most a quarter of the archive per report.
    width = min(4 * 96, size // 4)
    per_end = max(1, size // 64)
    latest = size - width - per_end + 1
    requests = tuple(
        (start, start + width, 500, 700)
        for first in (0, latest)
        for start in range(first, first + per_end)
    )
    return tuple(rows), requests
