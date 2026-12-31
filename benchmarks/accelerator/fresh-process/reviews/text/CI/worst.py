"""Audit seven-day status patterns in a two-on, two-off duty log."""


def example(n):
    """One unit contains two complete rotations, starting with two days off."""
    if not 1 <= n <= 4096:
        raise ValueError("Expected 1 through 4096 eight-day periods")
    data = b"0011" * (2 * n)
    requests = tuple((0, len(data), format(i, "07b").encode("ascii")) for i in range(128))
    return data, requests
