"""Stress the last bit of a result word and the first bit of the next.

Each triple keeps the files fixed while the term count crosses 64 or 512.
A misplaced row boundary can shift even the unchanged results. Separate
tiny files isolate the three final positions, and longer files place the
same literals at different alignments and against the right edge. Only
the larger set repeats terms, so the first triple crosses the boundary
even when the search engine merges identical queries.
"""

from random import Random


def _terms(rng, boundary):
    words = []
    rotation = rng.randrange(1024)
    for i in range(boundary + 1):
        # Cycle through lengths just below, at and above powers of two.
        if boundary == 64:
            size = min(1024, (1 << (3 + i // 3 % 8)) + i % 3 - 1)
            tail = bytes(rng.choice(b"abAB79:;\x00\x80\xfe") for _ in range(size - 1))
            words.append(bytes([128 + i]) + tail)
        else:
            size = (1 << (4 + i // 3 % 3)) + i % 3 - 1
            tag = f"{(i + rotation) % 1024:010b}".encode("ascii")
            words.append(tag + bytes(rng.choice(b"01") for _ in range(size - 10)))

    words[4] = b"\xff" * 8
    if boundary == 512:
        words[0] = words[128] = b"\x00"
        words[1:3] = [b"01", b"101"]
        # Repeated terms crossing internal 64-bit boundaries.
        for i in range(64, boundary, 128):
            words[i] = words[i - 1]
    return tuple(words)


def cases(seed):
    rng = Random(seed)
    for boundary in (64, 512):
        words = _terms(rng, boundary)
        a, b, c = words[-3:]
        # Only concatenating neighbors would complete the eight-byte marker.
        files = [a, b, c, b"", b, words[4][:3], words[4][3:]]
        edges = b"".join(
            word for i in range(64, boundary + 1, 64)
            for word in words[i - 2:i + 1]
        )
        pool = words[:4] + words[5:]
        for j in range(25):
            if boundary == 64:
                size = 1024 + j % 3 - 1
                data = rng.randbytes(size).replace(b"\xff", b"\x00")
            else:
                # Every binary triple occurs in this period. Frequent
                # window hits need full comparisons to reject most tags.
                size = 2048 + j % 3 - 1
                data = (b"00010111" * (size // 8 + 1))[:size]

            if j in (0, 23):
                insert = edges
            else:
                insert = b"".join(rng.sample(pool, 3 if boundary == 64 else 16))
            insert = insert[:size]
            space = size - len(insert)
            start = space if j % 4 == 3 else min(space, j % 4)
            files.append(data[:start] + insert + data[start + len(insert):])

        batch = tuple(files)
        for delta in (-1, 0, 1):
            yield batch, words[:boundary + delta]
