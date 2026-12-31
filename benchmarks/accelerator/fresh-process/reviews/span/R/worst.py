"""Inspect a burst of telemetry alarms at several window widths."""


def example(n):
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("Expected a size from 1 through 4096")

    size = max(300, 8 * n)
    first = size // 2 - 16
    # One reading per second. Only the 32 readings in the burst exceed 20.
    values = tuple(
        (i % 11 - 5) + (i // 11 % 5 - 2) + (40 if first <= i < first + 32 else 0)
        for i in range(size)
    )
    requests = []
    for j in range(min(n, 1024)):
        alarm, offset = divmod(j, 32)
        center = first + alarm
        radius = 90 + offset
        requests.append((center - radius, center + radius))
    return values, tuple(requests)
