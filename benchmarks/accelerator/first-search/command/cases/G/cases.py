"""Nested suffixes and duplicate search terms on both sides of bitmap boundaries."""

from random import Random


def _suffixes(text):
    return [text[-length:] for length in range(1, len(text) + 1)]


def _terms(pool, count, *copies):
    terms = [pool[i % len(pool)] for i in range(count)]
    terms[5] = b"\xfe\xfe"  # Even the full byte alphabet contains only one.
    for i, boundary in enumerate(range(64, count, 64)):
        terms[boundary - 1] = terms[boundary] = copies[i % len(copies)]
    return tuple(terms)


def cases(seed):
    rng = Random(seed)
    letters = bytes(rng.sample(range(1, 254), 200))
    a, b = letters[:1], letters[1:2]
    pad = b"\0" * 6200

    # All suffixes end together, then only a short tail survives.
    word = letters[:61]
    files = (pad + word, word[-23:] + pad, pad + word[:-1], b"", word)
    yield files, _terms(_suffixes(word), 65, word)

    # Frequent pairs give many false starts inside the second document.
    word = b"\0" * 120 + a
    noisy = a + (b"\0\0" + a) * 9000 + word[-70:]
    files = (word, noisy, word, b"", pad)
    yield files, _terms(_suffixes(word), 127, word[-80:])

    # The one-byte terminator has its own duplicate bits.
    unit = b"\xff\x80\n" + a
    word = unit * 31 + b"\0"
    files = (unit * 5500 + b"\0", b"\0", word[:-1], word, word[1:])
    yield files, _terms(_suffixes(word), 128, b"\0")

    # The longest word exists only across the first file boundary.
    word = letters[:126]
    files = (pad + word[:67], word[67:] + pad, b"", pad + word[35:])
    yield files, _terms(_suffixes(word), 129, word, word[67:])

    # Distinct long branches have a common chain of terminal suffixes.
    tail = letters[50:113]
    left, right = b"\xff" * 40 + tail, b"\0" * 40 + tail
    pool = _suffixes(left) + _suffixes(right)[len(tail):]
    files = (left * 101, right * 103, tail, left + right, left, b"", right)
    yield files, _terms(pool, 191, left, right)

    # The maximum-length term ends on the last byte of a full document.
    word = bytes(rng.randrange(1, 254) for _ in range(1024))
    pool = _suffixes(word[-159:]) + [word[i:] for i in range(32)]
    files = (word[1:], b"\0" * 64512 + word, word[:-1], b"", word)
    yield files, _terms(pool, 193, word, word[1:], word[-7:])

    # Restore terms over many documents, including empty rows.
    start = rng.randrange(256)
    word = (bytes(range(256)) * 2)[start:start + 256]
    files = tuple(b"" if i % 11 == 0 else b"\n" * 32 + word[-i:] for i in range(191))
    yield files + (word,), _terms(_suffixes(word), 257, word[-1:], word[-64:], word[-128:], word)

    # Repeated runs just below and above the duplicated length.
    word = a * 128
    files = (word, (a * 31 + b) * 950, a * 64, a * 65, b, a * 66, word * 19)
    yield files, _terms(_suffixes(word), 640, a * 65, word, a, b"\xfe\xfe")
