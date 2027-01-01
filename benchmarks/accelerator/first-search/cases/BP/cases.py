"""Repeated byte strings with independent changes to row and column order."""

from random import Random


def _reorder(items, rng):
    # The first two entries are distinct. Force an observable move even
    # when the shuffle happens to put another identical copy first.
    moved = list(items)
    rng.shuffle(moved)
    if moved[0] == items[0]:
        other = moved.index(items[1])
        moved[0], moved[other] = moved[other], moved[0]
    return tuple(moved)


def cases(seed):
    rng = Random(seed)
    tag = b"\x80" + bytes(rng.randrange(65, 91) for _ in range(4))
    variant = tag[:-1] + b"?"
    seam = b"\xff\x00"
    left, right = tag + seam[:1], seam[1:] + variant

    # Empty rows, uniform rows and a byte pair split between adjacent rows.
    yield (), (tag,) * 65
    yield (b"",) * 64, (tag, seam, tag)
    yield (tag,) * 64, (tag,) * 256
    yield (left, right, left, right), (seam, tag, seam, variant, tag)

    # A long periodic match can recur at many overlapping positions.
    run = b"ab" * 4100
    long_word = b"ab" * 512
    tail = long_word[:-1] + b"!"
    yield (run, run, b"", run[:1023]), (long_word, tail, long_word, tail) * 4
    yield (tail, run[:1023], tail, long_word), (tail, long_word) * 5

    # Keep a common set of files and searches for each four-way comparison.
    # Both seam bytes occur, but never together in one file.
    block = (tag + b"\nababa\n") * 11
    pages = (left, right, b"", block, variant, b"abab", tag, variant + tag)
    pool = (
        tag, seam, variant, left, right, tag + variant, variant + tag,
        b"\x00", b"\xff", b"\xfe", b"\n", b"ab", b"ba", b"aba", b"bab",
        b"abab", b"ababa", b"ababa\n", b"\naba", b"\n" + tag, tag + b"\n",
    )
    for width in (63, 64, 65, 127, 128, 129, 255, 256):
        files = pages * rng.randint(4, 8)
        columns = [pool[i % len(pool)] for i in range(width)]
        rng.shuffle(columns)
        columns[:2] = [tag, seam]
        # Repeat one term on both sides of each 64-bit boundary.
        for edge in range(64, width, 64):
            columns[edge - 1] = columns[edge] = tag
        columns[-1] = tag
        words = tuple(columns)
        other_files = _reorder(files, rng)
        other_words = _reorder(words, rng)
        yield files, words
        yield other_files, words
        yield files, other_words
        yield other_files, other_words
