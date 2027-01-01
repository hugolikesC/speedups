"""Literal searches with distant duplicate terms around 64-bit row boundaries."""

from random import Random


def cases(seed):
    rng = Random(seed)
    sizes = (63, 64, 65, 127, 128, 129, 191, 192, 193, 255, 256)
    salt = bytes(rng.sample(range(32, 127), 2))
    tags = tuple(b"\xff" + salt + bytes([i]) + b"\x00\n" for i in range(256))

    # Neighboring bits 63 and 64 belong to different duplicate families.
    # Alternate sparse, full and empty rows, then split a tag between files.
    for count in sizes:
        words = list(tags[:count])
        for boundary in range(64, count, 64):
            words[boundary - 1] = tags[1]
            words[boundary] = tags[0]
        words[-1] = tags[0]
        files = (
            tags[0], tags[1], tags[0] + tags[1], b"",
            b"".join(tags[2:count]), b"".join(words), b"",
            tags[0][:3], tags[0][3:],
        )
        yield files, tuple(words)

    # Give each of 64 documents its own pair. Rotate the duplicates in
    # each successive block so copies need different bit positions.
    lead = rng.randrange(128, 256)
    pairs = tuple(bytes([lead, b]) for b in rng.sample(range(256), 64))
    for count in sizes:
        words = tuple(pairs[(j + 17 * (j // 64)) % 64] for j in range(count))
        yield pairs, words

    # Identical terms fill complete blocks and part of a final block.
    # Even thousands of overlapping occurrences count once per term.
    for width, count in ((1, 65), (2, 129), (3, 193), (8, 255)):
        unit = rng.randbytes(1)
        term = unit * width
        other = bytes([unit[0] ^ 255])
        files = (term[:-1], unit * 8200, b"", other * width, term, term[:-1])
        yield files, (term,) * count

    # Long copies on opposite sides of a boundary differ at the last
    # byte. Two adjacent fragments also contain the entire term between them.
    for count in (65, 129, 193, 256):
        stem = b"\x80" + rng.randbytes(1022)
        whole, near = stem + b"\x00", stem + b"\x01"
        words = list(tags[:count])
        words[0] = words[-1] = whole
        for boundary in range(64, count, 64):
            words[boundary - 1] = near
            words[boundary] = whole
        cut = rng.randrange(1, len(whole))
        files = (whole[:cut], whole[cut:], whole, near, b"", stem)
        yield files, tuple(words)

    # Repeated prefixes align with, or drift across, successive blocks.
    for period in (63, 64, 65):
        unit = rng.randbytes(1)
        words = tuple(unit * (1 + j % period) for j in range(256))
        yield tuple(unit * n for n in (0, 1, 62, 64, 63, 65, 127, 66)), words

    # Interleave lengths so grouping terms by size must preserve the
    # original bit positions, including the top bit of each full block.
    widths = (1, 2, 3, 4, 7, 8, 9, 16)
    symbols = rng.sample(range(256), 64)
    mixed = tuple(bytes([b]) * widths[i % 8] for i, b in enumerate(symbols))
    files = (mixed[-1], mixed[0], b"".join(mixed[::2]), b"".join(mixed[1::2]))
    for count in (128, 193, 256):
        yield files, (mixed * 4)[:count]

    # No rows versus many empty rows with different strides.
    yield (), tags[:127] + (tags[0],)
    yield (b"",) * 64, tags[:128] + (tags[0],)
