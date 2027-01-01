"""Literal search cases at the boundaries of short byte strings."""

from random import Random


def cases(seed):
    rng = Random(seed)
    pad = b"\xff"
    mark = bytes([rng.randrange(128, 192)])

    # No rows, singleton rows and adjacent fragments in separate files.
    yield (), (mark, pad, mark)
    yield (b"", mark, b"", b"\n", b"\x00", pad), (
        mark, b"\x00", pad, b"\n", mark + b"\n", b"\n\x00", b"\x00\xff"
    )
    record = mark + b"\x00\n\xfe"
    yield (record[:1], record[1:], record[:2], record[2:], b""), (
        record, record[1:], record[:2], record[2:], record
    )

    # Exact fits, one byte too short, and one-byte errors at either end.
    # A pad cannot occur inside the literal. Try it on both sides.
    widths = (
        1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65,
        127, 128, 129, 255, 256, 511, 512, 1023, 1024,
    )
    for width in widths:
        word = bytes(rng.randrange(255) for _ in range(width))
        left = pad + word[1:]
        right = word[:-1] + pad
        files = (
            word, left, right, word[1:], word[:-1], word + pad, pad + word,
            word + pad + word, b"", word[:width // 2], word[width // 2:],
        )
        extra = tuple(rng.randbytes(4) for _ in range(122))
        words = (word, left, right) + extra[:60] + (word, word)
        yield files, words + extra[60:] + (pad, word)

    # Shift the only possible occurrence across different alignments.
    # Put duplicated queries on both sides of the 64-bit output boundaries.
    offsets = tuple(range(28)) + (31, 32, 63, 64)
    for width, count in (
        (1, 256), (2, 256), (3, 255), (4, 256), (7, 129), (8, 193),
        (16, 256), (31, 128), (63, 256),
    ):
        key = bytes(rng.randrange(255) for _ in range(width))
        files = tuple(
            data for offset in offsets
            for data in (pad * offset + key, key + pad * offset)
        )
        words = []
        for j in range(count):
            if j % 64 in (0, 63) or j == count - 1:
                words.append(key)
            elif j % 64 == 1:
                words.append(pad + key)
            elif j % 64 == 62:
                words.append(key + pad)
            elif j % 2:
                words.append(key[:-1] + bytes([j]))
            else:
                words.append(bytes([j]) + key[1:])
        yield files, tuple(words)

    # Overlapping repeats and a unique change at either endpoint.
    files = tuple(mark * n for n in range(32))
    files += tuple(mark * n + pad for n in range(32))
    yield files, tuple(w for n in range(1, 65) for w in (
        mark * n, mark * n + pad, pad + mark * n, mark * n
    ))

    # The longest literal also straddles a boundary between two short files.
    word = mark + rng.randbytes(1022) + b"\x00"
    gap = pad * (8200 - len(word))
    files = (word + gap, gap + word, word[:511], word[511:], b"", word)
    yield files, (word,) + tuple(word[i:i + 32] for i in range(127)) + (word,)
