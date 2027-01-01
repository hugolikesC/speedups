"""Long literals with identical ends and a one-byte change near the center."""

from random import Random


def _change(word, index, byte):
    return word[:index] + bytes((byte,)) + word[index + 1:]


def cases(seed):
    rng = Random(seed)

    # Flip each bit at the middle, alternating sides for even lengths.
    # Split a variant between adjacent documents and shift the intact
    # original against the left or right edge of a separate document.
    for n in (31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 257,
              511, 512, 513, 1023, 1024):
        word = b"\xf8" + rng.randbytes(n - 2) + b"\r"
        variants = []
        for bit in range(8):
            i = (n - 1 + bit % 2) // 2
            variants.append(_change(word, i, word[i] ^ (1 << bit)))
        split = rng.choice(variants)
        pad = rng.randrange(1, 18)
        doc = b"\x00" * pad + word if n % 2 else word + b"\xff" * pad
        files = (doc, split[:n // 2], split[n // 2:], b"")
        # Every full-width window across copies preserves the byte counts.
        if n >= 1023:
            files += (word * 4,)
        yield files, (split, word, *variants, word)

    # Nearly uniform material. Both halves of a changed literal also
    # occur around a separator, one byte short on opposite sides.
    for n in (67, 129, 191, 287, 521):
        fill, mark, stop = rng.sample((0, 10, 13, 128, 192, 254, 255), 3)
        word = bytes((fill,)) * n
        mid = n // 2
        stripe = tuple(_change(word, mid + d, mark) for d in range(-4, 5))
        center = stripe[4]
        near = center[1:] + bytes((stop,)) + center[:-1]
        files = (word * 3, near, center[:mid], center[mid:], stripe[-1])
        yield files, (word, *stripe, center)

    # Vary the middle value across output word boundaries. Separate
    # documents exercise different bits, including a repeated query.
    for count, n in ((63, 99), (64, 99), (65, 99), (129, 96), (256, 64)):
        word = rng.randbytes(n)
        values = rng.sample(range(256), count - 1)
        variants = tuple(_change(word, n // 2, b) for b in values)
        indices = (0, 62, 63, 64, 126, 127, 128, 192, count - 2)
        files = tuple(variants[i] for i in indices if i < len(variants))
        yield files, variants + (variants[0],)

    # Maximum literal width with overlapping windows on an eight-byte
    # cycle. The substituted byte belongs to an otherwise identical run.
    cycle = b"\xff\x00\n\x81" + rng.randbytes(4)
    doc = cycle * 1025
    word = doc[:1024]
    yield (doc,), tuple(_change(word, 512, word[512] ^ d) for d in range(16))

    # No document rows, even though the two long queries share both ends.
    yield (), (word, _change(word, 511, word[511] ^ 128))
