"""Long shared interiors with one-byte changes at either end."""

from random import Random


def cases(seed):
    rng = Random(seed)
    edges = tuple(bytes([v]) for v in rng.sample(range(1, 128), 64))

    # At the size limits, the last byte alone selects the matching term.
    prefix = b"\xff" + b"\0" * 1022
    words = tuple(prefix + e for e in edges)
    page = b"".join(words[:-1] + words[:1])
    yield (page, b"", words[2], words[0]), words

    # Every possible leading byte. Restore the same terms in reverse order.
    tail = b"\x80\n" * 127 + b"\0"
    words = tuple(bytes([v]) + tail for v in rng.sample(range(256), 256))
    yield words[:96] + words[:96][::-1], words

    # All edge bytes occur, but only two diagonals of the pair table do.
    core = bytes(range(128, 254))
    words = tuple(a + core + b for a in edges[:16] for b in edges[16:32])
    diagonal = b"".join(words[::17])
    opposite = b"".join(words[15:241:15])
    yield (diagonal * 12, opposite * 5, diagonal, b"", opposite), words

    # Cut either edge or the middle at a document boundary. Duplicate
    # both a complete record and a split one across the first 64 bits.
    core = bytes(rng.randrange(128, 256) for _ in range(510))
    words = tuple(e + core + e for e in edges)
    pieces = []
    for i, word in enumerate(words):
        cut = (1, 255, 511)[i % 3]
        pieces.extend((word[:cut], word[cut:]))
    yield tuple(pieces) + (words[0], words[-1]), words + (words[0], words[20])

    # Every adjacent pair is frequent in the middle file. Put complete
    # words before and after the short zero runs, then revisit both.
    zeros = bytes(511)
    words = tuple(zeros + e for e in edges) + tuple(e + zeros for e in edges)
    noise = b"".join(bytes(9) + e for e in edges)
    mixed = words[1] + noise * 80 + words[66]
    yield (words[0], words[1], mixed, b"", words[66], words[1]), words

    # Shuffle many duplicate records together with their single-byte tags.
    prefix = b"\xff" + b"\xfe\0\n\x81" * 23 + b"\xfe\x80"
    records = tuple(prefix + e for e in edges[:32])
    queries = list(records * 19 + edges[:32])
    rng.shuffle(queries)
    front = b"".join(records[:15])
    back = b"".join(records[15:30])
    yield (front * 12, back * 8, b"", front, back), tuple(queries)

    # Each changed last byte chooses a different family of nested suffixes.
    sizes = (31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 257,
             511, 512, 513, 1023, 1024)
    words = tuple(b"\x80" * (n - 1) + e for e in edges[:12] for n in sizes)
    full = b"".join(b"\x80" * (sizes[-1] - 1) + e for e in edges[:11])
    yield (full * 2, full[513:], full[:1023], full), words

    # Share a byte between consecutive records and traverse both ways.
    core = bytes(rng.randrange(128, 256) for _ in range(110))
    ring = edges[:24]
    words = tuple(a + core + b for a in ring for b in ring)
    forward = b"".join(a + core for a in ring) * 16 + ring[0]
    reverse = b"".join(a + core for a in reversed(ring)) * 16 + ring[-1]
    yield (forward, reverse, forward[:111], reverse[1:112]), words
