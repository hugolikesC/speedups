"""Literal search cases with missing documents and runs of empty records."""

from random import Random


def cases(seed):
    rng = Random(seed)
    marker = b"\xff" + rng.randbytes(6) + b"\x00\n"
    labels = tuple(bytes([i]) + marker for i in range(256))
    block = rng.randbytes(1024)
    blank = (b"",)

    # No documents at all, with one or several words per output row.
    yield (), (marker,)
    yield (), (marker,) * 65
    yield (), labels

    # Entirely empty batches on both sides of each 64-bit boundary.
    for count, width in (
        (1, 1), (2, 63), (7, 64), (8, 65),
        (31, 127), (32, 128), (33, 129), (47, 191),
        (48, 192), (49, 193), (63, 255), (64, 256),
    ):
        yield blank * count, labels[:width - 1] + (block,)

    # One occupied row moves between the edges of long empty runs.
    # Duplicate the marker at the first and last bit of each word.
    repeated = tuple(
        marker if i % 64 in (0, 63) else label for i, label in enumerate(labels)
    )
    for position in (0, 1, 31, 32, 62, 63):
        files = blank * position + (marker * 7,) + blank * (63 - position)
        yield files, repeated

    # A split surrounded by empty records and a separate intact copy.
    for cut, gap in ((1, 0), (63, 1), (512, 17), (1023, 58)):
        left, right = block[:cut], block[cut:]
        files = (b"", left) + blank * gap + (right, b"", block, b"")
        yield files, (block, left, right, block[cut - 1:cut + 1], block)

    # Empty records carry neither implicit separators nor whitespace.
    left, right = marker[:4], marker[4:]
    yield (left, b"", right), (marker, left + b"\n" + right, left + b"\0" + right)
    yield (b"", b" ", b"", b"\r", b"\n", marker), (b" ", b"\r\n", b"\n", marker)

    # Disjoint sets of labels in two occupied rows, separated by 30 blanks.
    for cut in (64, 173):
        first = b"".join(labels[:cut])
        second = b"".join(labels[cut:])
        yield blank * 24 + (first,) + blank * 30 + (second,) + blank * 8, labels

    # Alternate empty rows with distinct binary labels or single bytes.
    single = [bytes([i]) for i in range(256)]
    rng.shuffle(single)
    for parity in (0, 1):
        yield tuple(
            b"" if i % 2 == parity else labels[i] + marker * 2 + labels[255 - i]
            for i in range(64)
        ), labels
        yield tuple(
            single[i] if i % 2 == parity else b"" for i in range(64)
        ), tuple(single)

    # Long overlapping runs next to empty rows, near both size limits.
    for size in (1023, 1024, 1025, 8191, 8192, 8200):
        files = (b"", b"\x00" * size, b"", b"", marker, b"")
        yield files, (b"\x00", b"\x00" * 1024, marker, b"\x00" * 1023 + b"\xff")

    # Use both byte budgets in full while leaving 61 rows empty.
    files = (block * 8,) + blank * 30 + (bytes(8192),) + blank * 31 + (block[::-1] * 8,)
    yield files, tuple(block[i:] + block[:i] for i in range(0, 1024, 64))
