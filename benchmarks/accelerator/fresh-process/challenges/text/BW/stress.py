"""Overlapping byte matches with shared endings and independent window cuts."""


def _cuts(data, words):
    # All words here fit the full text. The last two cuts differ by one byte.
    n = len(data)
    return tuple(
        (left, right, word)
        for word in words
        for left, right in (
            (0, n), (1, n), (0, n - 1),
            (n - len(word), n), (n - len(word) + 1, n),
        )
    )


def cases():
    yield "empty", b"", ((0, 0, b"\x00"), (0, 0, b"\x00" * 64))

    yield "single", b"\xff", (
        (0, 1, b"\xff\xff"), (0, 1, b"\xff"), (0, 0, b"\xff"),
        (1, 1, b"\xff"), (0, 1, b"\x00"), (0, 1, b"\xff"),
    )

    yield "nested", b"aaaaa", (
        (0, 5, b"aaa"), (0, 5, b"a"), (0, 5, b"aaaaa"),
        (0, 5, b"aa"), (1, 4, b"aaa"), (1, 3, b"aaa"),
        (1, 5, b"aaaa"), (0, 5, b"aaa"),
    )

    data = b"abababa"
    yield "alternating", data, _cuts(data, (b"ababa", b"aba", b"ba", b"a"))

    data = b"cababadababaeababa"
    words = (b"cababa", b"ababa", b"dababa", b"aba", b"eababa", b"a", b"xababa")
    yield "forked", data, tuple(
        (left, end, word)
        for end in (6, 12, 18)
        for left in (0, end - 5, end - 3)
        for word in words
    )

    data = b"\x00\xff\x00\xff\x00\x80\xff\x00\xff\x00"
    yield "binary", data, _cuts(data, (
        data[5:], b"\xff\x00", data[:5], b"\x00", data[6:], b"\x00\xff\x00",
    ))

    data = b"\x00" * 65
    words = tuple(b"\x00" * k for k in (64, 1, 63, 2, 62, 31, 32, 33))
    yield "length-edge", data, _cuts(data, words + (b"\x80" + data[:63],))

    # One interrupted period. Some words require the interruption.
    data = b"abc" * 41 + b"ab!" + b"abc" * 51
    words = tuple(data[-k:] for k in (63, 1, 2, 3, 4, 6, 7, 32, 62, 64))
    words += (b"!abc", b"ab!abc", b"abcab!abc", b"?abc")
    yield "interrupted", data, tuple(
        (left, right, word)
        for left, right in ((0, len(data)), (0, 123), (123, len(data)),
                            (61, 185), (124, 129), (125, 129), (126, 129))
        for word in words
    )

    tail = b"\xff\x00\xff"
    data = b"".join(bytes((i,)) + tail for i in range(256))
    words = tuple(bytes((i,)) + tail for i in range(0, 256, 17))
    yield "alphabet", data, _cuts(data, words + (tail, tail[1:], tail[2:]))

    # A match at every legal start for each of the 64 lengths.
    data = b"z" * 4096
    yield "deep-chain", data, tuple(
        (17 * i % 257, len(data) - 31 * i % 257, b"z" * (64 - i % 64))
        for i in range(240)
    )

    # Ask for whole records first, then all proper suffixes. Finally exclude
    # just the first byte of each requested record while retaining its tail.
    tail = b"\xfc\xfd\xfe" * 21
    records = tuple(bytes((i,)) + tail for i in range(64))
    data = b"".join(records)
    whole = tuple((0, len(data), record) for record in records)
    ends = tuple((0, len(data), tail[i:]) for i in range(len(tail)))
    clipped = tuple((64 * i + 1, len(data), record) for i, record in enumerate(records))
    yield "fan-in", data, whole + ends + clipped

    # Four phases of the same period. Trim independently of the word ending.
    data = b"\x00\x01\x00\xff" * 1024
    yield "four-phases", data, tuple(
        ((end - width) % 4 + (width // 4) % 2, end - width % 3, data[end - width:end])
        for width in range(5, 65)
        for end in range(len(data), len(data) - 4, -1)
    )
