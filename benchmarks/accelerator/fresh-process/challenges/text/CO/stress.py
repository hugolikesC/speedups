"""Overlapping words at the edges of half-open byte windows."""


def _cuts(data, anchors):
    # Each anchor identifies an occurrence. Move either edge by just one byte.
    n = len(data)
    for index, (left, width) in enumerate(anchors):
        right = left + width
        word = data[left:right]
        # Alternate between long outer windows and cuts within the text.
        lo, hi = (left // 2, (right + n + 1) // 2) if index % 2 else (0, n)
        yield 0, n, word
        yield left, right, word
        yield left, right - 1, word
        yield left + 1, right, word
        yield lo, right, word
        yield lo, right - 1, word
        yield left, hi, word
        yield left + 1, hi, word


def _wide(period, n):
    data = (period * ((n + len(period) - 1) // len(period)))[:n]
    widths = (64, 63, 3, 1, 31, 32, 17, 2, 61, 7) * 3
    # Visit 30 evenly spaced fractions in a nonmonotone order.
    anchors = (((n - w) * ((13 * i) % 30) // 29, w) for i, w in enumerate(widths))
    return data, tuple(_cuts(data, anchors))


def cases():
    yield "empty-text", b"", ((0, 0, b"\x00"), (0, 0, b"\xff" * 64))
    yield "single-high", b"\xff", (
        (0, 1, b"\xff"), (0, 0, b"\xff"), (1, 1, b"\xff"),
        (0, 1, b"\xff\xff"), (0, 1, b"\x00"),
    )

    yield "overlap-three", b"aaaaa", (
        (0, 5, b"aaa"), (1, 4, b"aaa"), (1, 5, b"aaa"),
        (0, 4, b"aaa"), (0, 2, b"aaa"), (3, 5, b"aaa"),
        (1, 4, b"aaaa"), (0, 5, b"aaa"),
    )

    data = b"abababababa"
    yield "two-phases", data, tuple(_cuts(data, ((0, 5), (1, 5), (4, 3), (8, 3), (9, 2))))

    data = b"x" * 63
    yield "short-text", data, (
        (0, 63, b"x" * 64), (0, 63, data), (0, 62, data),
        (1, 63, data), (0, 63, b"x" * 62),
    )

    data = b"\x00" * 65
    yield "max-word", data, tuple(_cuts(data, ((0, 64), (1, 64), (1, 63), (64, 1))))

    data = b"ababa" * 31
    anchors = ((0, 3), (2, 3), (4, 2), (5, 5), (59, 7), (79, 64), (91, 64))
    yield "bordered-words", data, tuple(_cuts(data, anchors))

    data = b"\x00\xff" * 149
    yield "only-short-windows", data, tuple(
        (l, r, data[i:i + w])
        for w in (1, 2, 5, 16, 31, 63, 64)
        for i in (0, 1, 117, 182, len(data) - w)
        for l, r in ((i, i + w - 1), (i + 1, i + w), (i, i))
    )

    data = b"ab" * 128 + b"!" + b"ba" * 128
    strips = tuple(
        (l, r, word)
        for word in (b"ab", b"ba" * 15, b"ab" * 32, b"ba" * 32)
        for l, r in ((0, 513), (0, 256), (257, 513), (257 - len(word), 257))
    )
    anchors = ((225, 64), (255, 3), (256, 1))
    yield "one-break", data, strips + tuple(_cuts(data, anchors))

    data = b"".join(bytes((byte,)) * 8 for byte in range(256))
    runs = tuple((8 * value, w) for value in (0, 1, 127, 128, 254, 255) for w in (1, 3, 7, 8))
    joins = tuple((8 * value + 4, 8) for value in (0, 1, 127, 128, 254))
    yield "byte-runs", data, tuple(_cuts(data, runs + joins))

    yield ("long-unary", *_wide(b"\x00", 4096))
    yield ("long-phases", *_wide(b"\x00\x80\xff", 4093))
