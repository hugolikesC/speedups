"""Disjoint byte searches whose fragments complete a word across the cut."""


def _pair(label, left, gap, right, words, trims=(0,), extra=()):
    data = left + gap + right
    start = len(left) + len(gap)
    # Change the outside endpoints while keeping the inner cut fixed.
    requests = tuple(
        query
        for word in words
        for trim in trims
        for query in ((trim, len(left), word), (start, len(data) - trim, word))
    )
    return label, data, requests + extra


def _triple(label, word, left, gap_a, middle, gap_b, right):
    data = left + gap_a + middle + gap_b + right
    mid = len(left) + len(gap_a)
    end = mid + len(middle) + len(gap_b)
    return label, data, (
        (end, len(data), word),
        (0, len(left), word),
        (mid, mid + len(middle), word),
    )


def cases():
    yield _pair("short-halves", b"a", b"#", b"b", (b"ab",),
                extra=((0, 0, b"a"), (3, 3, b"b")))
    yield _pair("touching-ranges", b"ma", b"", b"pn", (b"ap", b"ma", b"pn"))
    yield _pair("single-gap", b"ba", b"#", b"by", (b"ab", b"b", b"#"))
    yield _pair("dense-overlaps", b"aaaa", b"!", b"aaaa", (b"aaa",), (0, 1, 0))
    yield _pair("hidden-match", b"xxab", b"ababa", b"ayy", (b"aba",),
                extra=((4, 9, b"bab"),))
    yield _triple("three-fragments", b"abcdef", b"abcdefab", b"#",
                  b"cd", b"##", b"efabcdef")

    word = b"\xff\x00\x80\x01"
    yield _pair("binary-seam", word + word[:2], b"\x00\xff", word[2:] + word,
                (word, b"\x00", b"\xff\x00"))
    ramp = bytes(range(256))
    yield _pair("no-sentinel", ramp, ramp[::-1], ramp,
                (b"\xff\x00", ramp[-32:] + ramp[:32], b"\x00", b"\xff", ramp[:2]))
    word = ramp[:64]
    yield _triple("edge-splits", word, word + word[:1], b"\x7f",
                  word[1:] + word + word[:63], b"\x7f" * 63, word[63:] + word)
    yield _pair("all-lengths", b"X" * 80, b"Y" * 64, b"X" * 79,
                tuple(b"X" * n for n in range(64, 0, -1)))

    yield _pair("long-periodic", b"ab" * 1023, b"\x00\xff", b"ab" * 1024,
                (b"ab" * 32,), tuple((11 * i) % 251 for i in range(120)))

    # Each side has a real match. Another full copy lies in the skipped gap.
    word = ramp[128:192]
    left = b"\xff" * 976 + word + b"\x00" * 959 + word[:17]
    right = word[17:] + b"\x00" * 929 + word + b"\xff" * 976
    yield _pair("long-sparse", left, word, right, (word,),
                tuple((43 * i) % 1321 for i in range(120)))
