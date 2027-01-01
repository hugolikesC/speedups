"""Mixed single bytes and adjacent pairs, including repeated query positions."""

from random import Random


def cases(seed):
    rng = Random(seed)
    alphabet = tuple(bytes([i]) for i in range(256))
    a, b, pad = rng.sample(alphabet[1:255], 3)
    mixed = (a + b, a, b, b + a, a + a, b + b, a + b, a)

    # A pair can be split across files or separated within one file.
    yield (), mixed
    yield (b"",) * 64, mixed
    yield (a, b, b"", b, a, a, b), mixed
    yield (a + pad + b, b + pad + a, a + b, b + a), mixed
    yield (a * 8200, a, b * 8191, b"", (a + b) * 4092), mixed
    short = (b"", a, b, a + b, b + a, b, a)
    yield short, (a + b, b)
    yield short, (b, a + b)

    # Embedded zero, invalid encodings, punctuation and line breaks are literal.
    yield (b"\x00", b"\xff", b"\xff\x00", b"\xc0\x80", b"\x80\xff"), (
        b"\x00", b"\x00\xff", b"\xff", b"\xff\x00", b"\xc0", b"\xc0\x80", b"\x80",
    )
    yield (b"\r", b"\n", b"\r\n", b".*\n", b"*.", b"\x00\n"), (
        b"\n", b"\r\n", b"\r", b"\n\r", b".", b".*", b"*", b"\x00\n",
    )

    # Zero padding must not turn a one-byte key into a pair.
    zero = b"\x00"
    yield (a, zero, a + zero, zero + a, b"", zero * 2), (
        a, zero + a, a + zero, zero, zero * 2, a, zero + a,
    )

    # Cover each possible byte next to a common first or last byte.
    for anchor in (b"\x00", b"\xff"):
        for half in (alphabet[:128], alphabet[128:]):
            words = tuple(w for x in half for w in (x, anchor + x))
            pairs = b"".join(words[1::4])
            files = (anchor, pairs, pairs[::-1], b"".join(half))
            yield files, words
            yield files, tuple(w[::-1] for w in words)

    # Duplicate a pair at opposite ends of the output across mask sizes.
    for size in (7, 8, 9, 31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256):
        symbols = rng.sample(alphabet, size)
        words = [x if i % 2 else x + pad for i, x in enumerate(symbols)]
        words[0] = words[-1] = a + b
        words[1] = words[-2] = b
        files = list(short)
        for _ in range(64 - len(files)):
            files.append(b"".join(rng.sample(words, 5)))
        yield tuple(files), tuple(words)

    # Move the only complete pair across a block boundary at the end of a file.
    for boundary in (8, 16, 32, 64, 128, 1024, 4096, 8192):
        prefix = pad * (boundary - 1)
        yield (prefix + a, b, b"", prefix + a + b), mixed
