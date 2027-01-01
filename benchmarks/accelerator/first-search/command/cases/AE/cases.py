"""Literal byte searches at the last legal start and across file boundaries."""

from random import Random


def _terms(word):
    suffixes = tuple(word[-size:] for size in range(2, 34))
    return (word, word[:1], word[-1:], word[:-1], b"\xfe" * 4,
            word, word[-1:], word[1:]) + suffixes


def cases(seed):
    rng = Random(seed)
    noise = bytes(rng.randrange(1, 254) for _ in range(20000))

    # The extra term needs bytes from the next file even at the real hit.
    word = b"\x00" + noise[123:188] + b"\xff"
    files = (noise + word[:33], word[33:] + noise, noise + word, noise)
    yield files, _terms(word) + (word + noise[:3],)

    # Maximum file and term lengths, with a second copy split after one byte.
    word = b"\xff" + b"p" * 1022 + b"\x00"
    files = (b"p" * 64512 + word, word[:1], word[1:], word)
    variants = tuple(bytes([i]) + word[1:] for i in range(1, 45))
    yield files, _terms(word) + variants

    # The missing last byte is a file of its own.
    word = b"\x80" + b"\x00" * 509 + b"\xff"
    files = (word, b"", b"\x00" * 24576 + word[:-1], word[-1:], b"", word)
    yield files, _terms(word) + tuple(b"\x00" * i for i in range(1, 65))

    # All byte values, with a cut between 127 and 128.
    ramp = bytes(range(256))
    word = b"\x00" + ramp + b"\xff"
    files = (ramp * 88 + word[:129], word[129:] + ramp, word, ramp + word)
    yield files, _terms(word) + tuple(bytes([i]) for i in range(256))

    # Repeat both the documents and the queries up to their count limits.
    pad = noise[:192]
    word = b"Shelf-" + noise[250:298] + b"\x00"
    group = (pad + word, pad + word[:13], word[13:] + pad,
             b"", pad + word[:-1] + b"!", pad + word)
    yield group * 32, _terms(word) * 16

    # Every adjacent pair is common. The third consecutive a is decisive.
    block = b"aabb"
    tail = b"aaabbaabb"
    word = block * 24 + tail
    files = (block * 5200 + word[:98], word[98:] + block * 500,
             block * 300 + word, word)
    yield files, _terms(word) + tuple(block * i + tail for i in range(1, 97))

    # A second line ending would match only if the two files were joined.
    word = b"\x00" + noise[1700:1760] + b"\n"
    other = word[:-1] + b"\r"
    files = (noise[:10000] + other[:31], other[31:] + noise[10000:] + word)
    yield files, _terms(word) + (other, other)

    # Split at every interior offset before a pair of genuine final hits.
    word = b"\xff" + noise[2200:2262] + b"\x00"
    parts = []
    for cut in range(1, len(word)):
        parts.extend((pad + word[:cut], word[cut:] + pad))
    yield tuple(parts) + (pad + word, word), _terms(word)
