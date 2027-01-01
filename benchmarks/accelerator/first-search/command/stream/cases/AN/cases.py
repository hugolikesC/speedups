"""Literal hits confined to the last bytes of a document.

A matcher that stops at the last full stride can miss a suffix. Reading
past the end can instead complete a truncated word with a padding byte
or the next document. Six consecutive lengths cover every alignment for
both two-byte and three-byte steps. Each real hit ends exactly at EOF.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    alphabet = bytes(i for i in range(1, 254) if i not in (10, 13))
    tags = bytes(rng.sample(alphabet, 96))

    def raw(n):
        return bytes(rng.choices(alphabet, k=n))

    def record(n, i, stop=0):
        return raw(n - 2) + bytes((tags[i], stop))

    # Two-byte words. Half of the possible tags never precede a zero.
    files = tuple(record(509 + i % 6, i) for i in range(48))
    yield files, tuple(bytes((tag, 0)) for tag in tags)

    # Nested short hits with a wrong leading byte as a control.
    files = tuple(record(1021 + i % 6, i, 255) for i in range(48))
    terms = [f[-k:] for f in files for k in (3, 4, 5)]
    terms.extend(b"\xfe" + f[-2:] for f in files)
    yield files, tuple(terms)

    # Split each suffix just before its final zero, then supply it intact.
    files, terms = [], []
    for i in range(18):
        f = record(1533 + i % 6, i)
        files.extend((f[:-1], f[-1:], f))
        terms.extend(f[-k:] for k in (7, 8, 9, 31, 32, 33, 63, 64, 65))
        terms.append(f[-33:-1] + b"\xff")
    yield tuple(files), tuple(terms)

    # A common terminal pair occurs throughout the periodic filler.
    # Only the final pair follows a requested tag. Its twin changes one byte.
    period = (tags[-1:] + b"\xff\0") * 342
    files, terms = [], []
    for i in range(32):
        f = period[-(1020 + i % 6):] + bytes((tags[i], 255, 0))
        files.extend((f, f[:-1] + b"\xfe"))
        terms.extend(f[-k:] for k in range(5, 21))
        terms.append(f[-20:-1] + b"\xff")
    yield tuple(files), tuple(terms)

    # Maximum-length terms, exact fits and a byte missing at either end.
    files, terms = [], []
    for i in range(12):
        f = record(1024, i)
        files.extend((f[1:], f, raw(1 + i % 6) + f, f[:-1]))
        terms.extend((f[2:], f[1:], f, b"\xfe" + f[1:]))
    yield tuple(files), tuple(terms)

    # Duplicate a suffix across each 64-bit boundary alongside single bytes.
    full = tuple(record(765 + i % 6, i) for i in range(31))
    pool = [f[-k:] for f in full for k in range(2, 16)]
    rng.shuffle(pool)
    draws = pool + rng.choices(pool, k=64 * 60 - len(pool))
    rng.shuffle(draws)
    terms = []
    for i in range(64):
        block = draws[i * 60:(i + 1) * 60]
        terms.extend((pool[i], b"\0", b"\xfe", *block, pool[i + 1]))
    yield (b"", *full, *(f[:-1] for f in full), b""), tuple(terms)
