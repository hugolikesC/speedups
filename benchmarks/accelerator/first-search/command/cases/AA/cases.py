"""Catalog rows encountered in opposite directions on alternating passes."""

from random import Random


def _rows(items, pairs, width, stride, separator=b"|"):
    ring = items + items
    lines = []
    for k in range(pairs):
        start = (k * stride) % len(items)
        group = ring[start:start + width]
        lines.append(separator.join(group) + b"\n")
        lines.append(separator.join(group[::-1]) + b"\n")
    return tuple(lines)


def cases(seed):
    rng = Random(seed)
    codes = tuple(b"SKU%04d" % n for n in rng.sample(range(1000, 10000), 512))
    missing = (b"SKU0000",)

    # Recover every item, including duplicates at both ends of the list.
    shelf = codes[:64]
    yield _rows(shelf, 24, 64, 0), shelf + missing + shelf[::-1]

    # Individual codes recur in both directions. Adjacent pairs do not.
    neighbors = tuple(zip(codes[:127], codes[1:128]))
    forward = tuple(a + b" | " + b for a, b in neighbors)
    backward = tuple(b + b" | " + a for a, b in neighbors)
    yield _rows(codes[:128], 35, 40, 11, b" | "), forward + backward + missing

    # Split a code between two files. A newline never starts another row
    # inside a file, even where adjacent files would complete the match.
    lines = _rows(codes[:96], 16, 96, 7)
    cut = 48 * 8 + 3
    parts = tuple(piece for line in lines for piece in (line[:cut], line[cut:]))
    yield parts, codes[:96] + (b"SKU", b"\nSKU", b"\n", b"U") + missing

    # Look for overlapping runs and suffixes that finish together.
    bars = tuple(b"=" * i for i in range(1, 65))
    rails = tuple(b"rail-" + bar + b"end" for bar in bars)
    tails = tuple(bar + b"end" for bar in bars)
    yield _rows(rails, 20, 20, 9), rails + tails + bars + missing

    # All the long keys share the same adjacent byte pairs. Insert a
    # dense run of near misses after some matches, before the return pass.
    keys = tuple(b"A" * i + b"B" + b"A" * (129 - i) for i in range(1, 129))
    rows = _rows(keys, 8, 24, 17)
    # The final two As extend the next run, creating two extra matches.
    dense = rows[0] + b"AAAABAA" * 2048 + rows[1]
    yield (dense,) + rows[2:], keys + keys[::4] + missing

    singles = tuple(bytes([i]) for i in range(256))
    tags = tuple(s + b"\xff\0" + c + s for s, c in zip(singles, codes[:128]))
    yield _rows(tags, 24, 40, 13), tags + singles + tags[::-1] + missing

    # A full-length file and full-length keys differing near their ends.
    blocks = tuple(code + b"." * 1010 + code for code in codes[:32])
    changed = tuple(block[:-1] + b"?" for block in blocks[::2])
    full = b"".join(blocks + blocks[::-1])
    yield (full, b"".join(changed[::-1]), b""), blocks + changed + missing

    # Empty documents between shelves must not inherit any previous hits.
    rows = _rows(codes, 64, 36, 9)
    files = tuple(doc for a, b in zip(rows[::2], rows[1::2]) for doc in (a, b"", b))
    yield files, codes + codes[:127][::-1] + missing
