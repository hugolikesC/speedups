"""Compare short binary motifs at startup and shutdown of a logic trace."""

from itertools import product


def example(n):
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("Expected an integer size from 1 through 4096")

    length = 8 * n
    width = min(128, length // 2)
    order = min(9, width)
    # A square wave sampled four times per cycle settles high at shutdown.
    data = b"\x00\x00\xff\xff" * ((length - width) // 4) + b"\xff" * width
    words = tuple(bytes(bits) for bits in product((0, 255), repeat=order))
    requests = tuple(
        (left, left + width, word)
        for left in (0, length - width)
        for word in words
    )
    return data, requests
