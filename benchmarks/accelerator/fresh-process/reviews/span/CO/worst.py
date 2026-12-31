"""Progressive startup and shutdown summaries of a recorded test signal."""


def example(n):
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("Expected an integer n from 1 through 4096")
    size = 8 * n
    values = tuple(128 - abs(i % 512 - 256) for i in range(size))
    requests = tuple(
        span
        for width in range(1, min(n, 512) + 1)
        for span in ((0, width), (size - width, size))
    )
    return values, requests
