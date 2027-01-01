"""Literal searches where checking the first and last pair cannot decide a hit."""

from random import Random


def _records(rng, ends, width, count):
    """Keep the same two bytes at each end and vary the interior."""
    left, right = ends
    tag_size = 1 if width == 5 else 2
    tags = rng.sample(range(1 << (8 * tag_size)), count)
    padding = width - 4 - tag_size
    return tuple(left + rng.randbytes(padding // 2) + tag.to_bytes(tag_size, "little")
                 + rng.randbytes(padding - padding // 2) + right for tag in tags)


def cases(seed):
    rng = Random(seed)
    edges = ((b"[[", b"]]"), (b"\0\xff", b"\n\x80"),
             (b"//", b"//"), (b"a\0", b"\0a"))

    # Change the middle width around common comparison boundaries.
    # One record is split between files, another splices two interiors.
    for width in (5, 6, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129):
        r = _records(rng, rng.choice(edges), width, 13)
        cut = rng.randint(2, width - 2)
        files = (r[7] + r[10], b"", r[4][:cut], r[4][cut:], r[12] * 3,
                 r[11] + r[5], r[8][:cut] + r[9][cut:])
        yield files, r[:10] + (r[7], r[5])

    # Duplicate terms land in separate bits. Switch from dense to sparse
    # matches and include files containing only unrelated records.
    for count in (63, 64, 65, 127, 128, 129, 191, 192, 193, 255, 256):
        r = _records(rng, edges[1], 12, count + 5)
        words = r[:count - 1] + (r[0],)
        sparse = b"".join(w for j, w in enumerate(words) if j % 64 in (0, 1, 62, 63))
        files = (b"".join(words), b"".join(r[count:]) * 4, sparse,
                 b"\0" + words[2] * 25 + b"\n", b"")
        yield files, words

    # Longer terms also share extended ends or differ at just one byte.
    for width in (255, 256, 257, 511, 512, 513, 1023, 1024):
        a, b, c, d, e = _records(rng, rng.choice(edges), width, 5)
        split = width // 2
        changed = a[:split] + bytes([a[split] ^ 1]) + a[split + 1:]
        mixed = a[:32] + c[32:-32] + a[-32:]
        yield (a, c + b, mixed[:split], mixed[split:], d + e, e), (a, b, mixed, changed, d, b)

    # No documents, followed by many small independent documents.
    records = _records(rng, edges[3], 9, 130)
    yield (), records[:8]
    yield tuple(b"" if i % 5 == 0 else records[2*i] for i in range(64)), records

    # Periodic byte pairs give many overlapping copies. Break just one
    # repetition and retain the same pair on each side of the break.
    pair = rng.choice((b"aa", b"\0\0", b"\xff\n", b"\x80\0"))
    words = tuple(pair * n for n in (2, 3, 5, 8, 32, 128, 512))
    words += _records(rng, (pair, pair), 16, 9)
    yield (pair * 4100, pair * 2047 + words[-1] + pair * 2041, pair * 4092), words

    # Fill the word budget with long records of equal width.
    records = _records(rng, edges[2], 1024, 17)
    yield (records[-1], records[15]), records[:16]
