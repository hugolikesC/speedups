"""Check status markers and padding at both ends of a sparse storage image."""


def example(n):
    padding = bytes(4 * (n - 1))
    data = padding + b"OCCUPIED" + padding
    size = len(data)
    tags = tuple((0, size, word) for word in (b"OCCUPIED", b"RESERVED", b"RELEASED"))
    width = min(64, len(padding))
    ends = ((0, width), (size - width, size))
    probes = tuple(
        (left, right, bytes(length))
        for length in range(9, width + 1)
        for left, right in ends
    )
    return data, tags + probes
