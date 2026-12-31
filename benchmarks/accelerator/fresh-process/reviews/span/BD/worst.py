"""A throughput display requesting longer lookbacks from the latest reading."""


def example(n):
    """Each production cycle contributes eight signed deviations from target."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("Expected 1 to 4096 cycles")
    profile = (-3, -2, -1, 0, 2, 4, 1, -1)
    values = tuple(x + cycle % 5 - 2 for cycle in range(n) for x in profile)
    end = len(values)
    windows = tuple((end - width, end) for width in range(1, min(n, 1024) + 1))
    return values, windows
