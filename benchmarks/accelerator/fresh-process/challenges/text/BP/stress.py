"""Overlapping binary matches at both ends of a half-open query window."""


def _edges(data, probes):
    # Moving either endpoint by one crosses just one possible match.
    n = len(data)
    return tuple(
        query
        for start, word in probes
        for query in (
            (0, start + len(word) - 1, word),
            (0, start + len(word), word),
            (start, n, word),
            (start + 1, n, word),
        )
    )


def cases():
    yield "empty-source", b"", (
        (0, 0, b"\0"), (0, 0, b"\xff"), (0, 0, b"\xff\0" * 32),
    )

    yield "one-zero", b"\0", (
        (0, 1, b"\0"), (0, 0, b"\0"), (1, 1, b"\0"),
        (0, 1, b"\xff"), (0, 1, b"\0\0"), (0, 1, b"\0"),
    )

    word = b"\xff\0\xff"
    yield "shared-byte", b"\xff\0\xff\0\xff", tuple(
        (l, r, word) for l, r in (
            (0, 5), (1, 5), (0, 4), (1, 4), (2, 5), (0, 3), (3, 5), (0, 5),
        )
    )

    data = b"\0\0\xff\xff" * 2 + b"\0"
    yield "paired-markers", data, _edges(data, (
        (1, b"\0\xff\xff\0"), (5, b"\0\xff\xff\0"),
        (3, b"\xff\0\0\xff"), (2, b"\xff\0\0\xff"),
        (0, b"\xff\0"), (7, b"\xff\0"),
    ))

    data = b"\0" + b"\xff" * 61 + b"\0"
    yield "short-by-one", data, (
        (0, 63, data), (0, 63, data + b"\xff"), (0, 63, b"\0" + data),
        (0, 62, data), (1, 63, data), (1, 62, b"\xff" * 61),
    )

    data = b"\xff" + bytes(62) + b"\xff"
    yield "exactly-64", data, (
        (0, 64, data), (0, 63, data), (1, 64, data),
        (0, 64, bytes(63) + b"\xff"), (0, 64, b"\xff" + bytes(63)),
        (0, 63, data[:-1]), (1, 64, data[1:]), (1, 63, bytes(62)),
    )

    data = b"\xff" * 65
    yield "high-overlap", data, _edges(data, (
        (i, b"\xff" * width) for width in (1, 31, 32, 33, 63, 64) for i in (0, 1)
    ))

    data = bytes(129)
    yield "all-zero-widths", data, tuple(
        (l, r, bytes(width))
        for width in range(1, 65)
        for l, r in ((0, 129), (65, 65 + width), (65, 64 + width))
    )

    block = bytes(range(63)) + b"\xff"
    data = b"\xff" + block * 5 + b"\0"
    yield "shifted-blocks", data, _edges(data, (
        (i, data[i:i + 64]) for i in (0, 1, 2, 31, 32, 33, 63, 64, 65, 127, 257, 258)
    ))

    data = bytes(range(256)) * 3
    yield "byte-wrap", data, _edges(data, (
        (i, data[i:i + width])
        for i in (0, 192, 193, 254, 255, 256, 511, 512, 704)
        for width in (1, 2, 63, 64)
    ))

    data = b"\0\xff" * 2048
    yield "alternating-wide", data, _edges(data, (
        (i, data[i:i + width]) for i, width in zip(range(1024, len(data), 31), range(5, 65))
    ))

    # Each distinct 64-byte word agrees with all its rivals for 63 bytes.
    body = b"".join(bytes(62) + b"\xff" + bytes((tag,)) for tag in (*range(59), 255))
    data = bytes(127) + body + b"\xff" * 128
    starts = range(127, 127 + len(body), 64)
    requests = _edges(data, ((i, data[i:i + 64]) for i in starts))
    yield "last-byte-tags", data, requests[::2] + requests[1::2][::-1]
