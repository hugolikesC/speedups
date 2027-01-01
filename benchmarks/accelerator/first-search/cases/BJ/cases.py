"""Long binary literals with interior zero bytes, including near matches."""

from random import Random


def _binary(rng, length):
    data = bytearray(rng.randbytes(length))
    data[0] = data[-1] = 0
    data[254:258] = b"\xff\0\0\n"
    data[length // 2] = 0
    data[-3] = 0
    return bytes(data)


def _flip(word, i):
    return word[:i] + bytes((word[i] ^ 1,)) + word[i + 1:]


def cases(seed):
    rng = Random(seed)

    # Split a literal at an internal zero. Other files have the same prefix
    # before that zero and differ only at or past it, including the final byte.
    for n in (512, 513, 639, 640, 767, 768, 1023, 1024):
        word = _binary(rng, n)
        k = n // 2
        files = (word[:k], word[k:], b"", word + b"\n", b"\xff" + _flip(word, k))
        yield files, (word, _flip(word, k), _flip(word, n - 1), _flip(word, n - 3))

    # Repeated zeros with a lone marker. The offset matters even when the
    # first and last bytes agree. Include many overlapping all-zero matches.
    zeros = bytes(1024)
    for k in (1, 255, 512, 1022):
        marker = bytes((rng.randint(128, 255),))
        sparse = zeros[:k] + marker + zeros[k + 1:]
        files = (zeros[:-1], zeros, sparse, zeros + b"\0")
        yield files, (sparse, sparse[::-1], zeros, zeros[:512], b"\0" + sparse[:-1])

    # Unaligned matches and end-of-file matches around block boundaries.
    # Put long terms on either side of output word boundaries, with duplicates.
    for start in (1023, 3073, 4095, 4096):
        word = _binary(rng, 1024)
        words = [bytes((i, 0, 255 - i)) for i in range(256)]
        words[63] = words[255] = word
        words[64] = _flip(word, 0)
        words[127] = word[:512]
        words[128] = _flip(word, 511)
        files = (b"",) * 62 + (word[:-1], rng.randbytes(start) + word)
        yield files, tuple(words)

    # A full 16 KiB of equal-length terms. Each alternative changes only
    # one interior byte. The three distinct versions occur back to back.
    for n in (512, 1024):
        base = _binary(rng, n)
        positions = rng.sample(range(1, n - 1), 16384 // n - 1)
        words = (base,) + tuple(_flip(base, i) for i in positions)
        yield (words[-1] + base + words[1],), words

    # A file exactly as long as two competing overlapping terms.
    short = _binary(rng, 513)
    yield (short[1:],), (short, short[1:], short[:-1])

    # A periodic document with embedded nulls, then no complete window.
    unit = b"\0\n\xff" + rng.randbytes(4) + b"\0"
    word = unit * 128
    yield (unit * 1025,), (word, word[1:] + word[:1], _flip(word, 512))
    yield (word[:512], word[512:]), (word,)
    yield (b"",) * 64, (word[:512], word)
    yield (), (word,)
