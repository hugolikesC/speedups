"""Literal search cases for small dictionaries and the full byte alphabet."""

from random import Random


def cases(seed):
    rng = Random(seed)
    values = list(range(256))
    rng.shuffle(values)
    data = bytes(values)
    units = tuple(bytes((v,)) for v in values)
    ordered = tuple(bytes((v,)) for v in range(256))

    # No rows, then a full batch of empty rows.
    yield (), units
    yield (b"",) * 64, units

    # Vary the final occupied bit around common packing boundaries.
    # Consecutive documents alternate the sets of bytes they contain.
    for size in (
        1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65,
        127, 128, 129, 191, 192, 193, 255, 256,
    ):
        files = (
            data[:size],
            data[size:],
            data[::2],
            data[1::2],
            units[size - 1] * (size + 1),
            b"",
            units[0],
        )
        yield files, units[:size]

    # Isolate every byte in its own row. Then remove one byte at a
    # time, with dictionary positions independent of document order.
    for start in range(0, 256, 64):
        yield units[start:start + 64], ordered
        complements = tuple(
            data[:i] + data[i + 1:] for i in range(start, start + 64)
        )
        yield complements, ordered

    # Separate the eight bit positions of the byte values. Each byte
    # has a distinct pattern of appearances across these documents.
    planes = tuple(
        bytes(v for v in values if v & (1 << bit)) for bit in range(8)
    )
    yield planes, units

    # Repeated labels occupy separate positions across the whole row.
    special = (b"\x00", b"\xff", b"\n", b"\x80", b"\r", b"\t", b"\xfe")
    for distinct in (1, 2, 3, 7):
        words = tuple(special[i % distinct] for i in range(256))
        files = tuple(label * 257 for label in special) + (b"", data, b"abc")
        yield files, words

    # Long runs include one exceptional byte at the first or last slot.
    yield (
        b"\x00" * 8199 + b"\xff",
        b"\n" * 8192,
        b"\xff" + b"\x80" * 8183,
    ), units

    # A few longer terms switch away from a pure one-byte dictionary.
    # Some sequences break across file boundaries.
    a, b, c = units[:3]
    parts = (a, b, c, b"", a + b, b + c, a + b + c)
    yield parts, units[:253] + (a + b, b + c, a + b + c)
