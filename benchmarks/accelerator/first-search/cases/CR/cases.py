"""Shared interior bytes with mismatched ends and nearly complete matches."""

from random import Random


def cases(seed):
    rng = Random(seed)
    marks = [bytes([v]) for v in rng.sample(range(1, 128), 32)]

    # Every pair of end markers is a query. Each row rotates one end,
    # so seeing both markers somewhere in a row does not resolve a pair.
    for middle in (b"\xff\x00\xfe\r\n\x80\xff", bytes(rng.sample(range(128, 256), 15))):
        for size in (2, 3, 5, 8, 11, 15, 16):
            left = marks[:size]
            right = marks[16:16 + size]
            words = tuple(x + middle + y for x in left for y in right)
            rows = [middle, b"".join(x + middle + b"\x00" + middle + y
                                     for x, y in zip(left, right))]
            for shift in range(size):
                rotated = right[shift:] + right[:shift]
                rows.append(b"".join(x + middle + y for x, y in zip(left, rotated)))
            yield tuple(rows), words

    # Identical runs differ by one byte or one repetition. Split a match
    # between files and repeat a damaged copy before the intact last copy.
    left, right, other, end, fill = marks[:5]
    for width in (5, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65,
                  127, 128, 129, 255, 256, 257, 512, 1024):
        run = fill * (width - 2)
        word = left + run + right
        shorter = left + run[:-1] + right
        cut = rng.randrange(1, width - 1)
        damaged = word[:cut] + b"\xff" + word[cut + 1:]
        words = (word, other + run + right, left + run + end, run, shorter, word)
        files = (
            word[:cut], word[cut:], b"", other + run + end, shorter,
            left + run + fill + right, damaged * 5, damaged + word,
            other + run + right + left + run + end,
        )
        yield files, words

    # The only varying byte sits between two copies of the same fragment.
    # For each code, spoil the leading marker in one copy and the trailing
    # marker in another. Then intersperse a few unmodified records.
    fragment = b"\x00\xff\x80\n\x00"
    order = rng.sample(range(256), 256)
    for size in (8, 31, 64, 129, 256):
        words = tuple(left + fragment + bytes([v]) + fragment + right
                      for v in order[:size])
        near = [b"\x00" + w[1:] + w[:-1] + b"\x00" for w in words]
        decoys = b"".join(near)
        for i in range(0, size, 7):
            near[i] += words[i]
        files = (decoys, b"".join(near), decoys + words[0], fragment * size)
        yield files, words
