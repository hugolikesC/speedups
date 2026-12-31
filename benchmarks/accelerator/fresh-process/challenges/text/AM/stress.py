"""Byte patterns with shared ends and distinct match boundaries."""


def _pair(name, data, requests):
    """Reflect both windows and words to exchange prefixes and suffixes."""
    yield name + "_prefix", data, requests
    n = len(data)
    yield name + "_suffix", data[::-1], tuple(
        (n - r, n - l, word[::-1]) for l, r, word in requests
    )


def cases():
    yield "empty_text", b"", (
        (0, 0, b"\x00"),
        (0, 0, b"\x00" * 63),
        (0, 0, b"\x00" * 63 + b"\xff"),
    )

    yield "short_runs", b"\x00" * 5 + b"\xff" + b"\x00" * 3, (
        (0, 5, b"\x00" * 2),
        (1, 5, b"\x00" * 3),
        (0, 5, b"\x00" * 5),
        (0, 5, b"\x00" * 6),
        (5, 5, b"\xff"),
        (0, 9, b"\x00"),
        (1, 9, b"\x00" * 4 + b"\xff"),
        (6, 9, b"\x00" * 2),
        (5, 9, b"\xff\x00\x00\x00"),
    )

    # A one-byte shift can drop a match even in a full-width window.
    body = b"\x00\x80\x7f" * 21
    a, b, c, d = tuple(body + bytes((i,)) for i in (1, 2, 3, 255))
    yield from _pair("packet", a + b + c + d, (
        (0, 64, a),
        (1, 65, a),
        (63, 127, b),
        (64, 128, b),
        (0, 192, c),
        (192, 256, d),
        (129, 256, body + b"\xfe"),
        (0, 256, body + b"\x00"),
        (64, 192, body),
        (0, 256, body + b"\x80"),
    ))

    # Every length has a periodic match and a near miss.
    data = b"\xff\x00" * 72 + b"\xff"
    requests = tuple(
        (width % 3, len(data) - width % 5, word)
        for width in range(1, 65)
        for word in (data[:width], data[:width - 1] + b"\x7f")
    )
    yield from _pair("periodic", data, requests)

    # Each marker starts 64 nested patterns. Clip the two outer copies
    # independently, leaving the middle copies intact.
    markers = (b"\x00", b"\x80", b"\xff")
    body = bytes(range(1, 64))
    cycle = b"".join(m + body for m in markers)
    requests = tuple(
        (offset + (1 if width % 3 == 0 else 0),
         3 * len(cycle) + offset + width - width % 2,
         marker + body[:width - 1])
        for width in range(1, 65)
        for offset, marker in zip((0, 64, 128), markers)
    )
    yield from _pair("nested", cycle * 4, requests)

    # Adjacent words share 31 bytes of payload. Every individual code
    # byte appears, but only half of the two-byte combinations occur.
    guard = b"\xff" * 31
    codes = tuple(bytes((x, y)) for x in range(16) for y in range(128, 142))
    data = guard + b"".join(code + guard for code in codes if sum(code) % 2 == 0)
    yield "shared_guards", data, tuple(
        (0, len(data), guard + code + guard) for code in codes
    )

    # An odd multiplier permutes byte values, including 0 and 255 here.
    tags = tuple(73 * i % 256 for i in range(240))
    header = bytes(range(15))
    data = b"".join(header + bytes((i,)) for i in range(256))
    yield "all_bytes", data, tuple(
        (16 * t + 1 if t % 4 == 1 else 0,
         16 * t + 15 if t % 4 == 2 else len(data),
         header + bytes((t,)))
        for t in tags
    )

    # The zero tag joins two runs into 127 zeros. Other present tags
    # finish one record each. Most requested tags never occur.
    common = b"\x00" * 63
    words = tuple(common + bytes((t,)) for t in tags)
    data = b"".join(words[37 * i % len(words)] for i in range(64))
    requests = tuple((0, len(data), word) for word in words)
    yield from _pair("dense", data, requests)
