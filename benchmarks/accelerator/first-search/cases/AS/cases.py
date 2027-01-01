"""Literal searches where successive documents look like one continuous record."""

from random import Random


def cases(seed):
    rng = Random(seed)
    label = bytes(rng.sample(range(65, 91), 8))
    record = b"\x00" + label + b"\xff\n"
    words = (record, label, b"\x00", b"\xff\n", label, record[-1:])

    # A run of empty files and a record split into single-byte documents.
    yield (), words
    yield (b"",) * 64, words
    yield tuple(bytes([b]) for b in record), words
    yield (record[:1], record[1:-2], b"", record[-2:], record), words

    # A separator can be a file of its own, part of a complete record,
    # or absent altogether. No byte value is reserved for joining files.
    left = b"sheet/" + label[:4]
    right = label[4:] + b"/row"
    for sep in (b"", b"\x00", b"\n", b"\r\n", b"\xff", b"\xe2\x82"):
        whole = left + sep + right
        files = (left, right, b"", left, sep, right, whole, left + sep, right)
        yield files, (whole, left + right, left + sep, sep + right, label, whole)

    # Move the cut around powers of two, then split a maximum-length term.
    # Whole matches touch opposite ends of their own documents.
    for size, cuts in (
        (130, (1, 2, 7, 8, 15, 16, 31, 32, 63, 64, 65, 129)),
        (1024, (1, 511, 512, 513, 1023)),
    ):
        term = b"\x00" + rng.randbytes(size - 2) + b"\xff"
        for cut in cuts:
            a, b = term[:cut], term[cut:]
            files = (a, b, a, b"", b, term + b"!", b"!" + term, a, b)
            yield files, (term, a, b, a[-8:] + b[:8], term[1:] + b"\n", term)

    # Long repeated runs put the only change at a document boundary.
    for size in (4095, 4096, 4097, 8200):
        run = label[:1] * (size - 1)
        bridge = run[-511:] + b"\x00\xff" + run[:511]
        files = (run + b"\x00", b"\xff" + run, b"", bridge, run[:1024])
        yield files, (bridge, b"\x00\xff", run[:1024], run[:65], bridge)

    # Repeat boundary terms on either side of output word boundaries.
    # The stream also has genuine occurrences in two separate rows.
    tiles = tuple(bytes([i]) + label + bytes([255 - i]) for i in range(64))
    joins = tuple(a[-3:] + b[:3] for a, b in zip(tiles, tiles[1:]))
    files = tiles[:20] + (joins[0],) + tiles[21:63] + (joins[-1],)
    for width in (63, 64, 65, 127, 128, 129, 256):
        yield files, tuple(joins[i % len(joins)] for i in range(width))

    # Every fragment is shorter than the containing document. Only one byte
    # of a 64-byte term falls on the other side of each cut.
    blocks = tuple(rng.randbytes(128) for _ in range(32))
    for cut in (1, 63):
        spans = tuple(a[-cut:] + b[:64 - cut] for a, b in zip(blocks, blocks[1:]))
        files = blocks + (spans[0], b"", spans[-1], blocks[0])
        yield files, tuple(spans[i % len(spans)] for i in range(192))
