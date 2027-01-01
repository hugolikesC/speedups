"""Periodic byte streams with a single break in the pattern."""

from random import Random


def cases(seed):
    rng = Random(seed)

    # Repeat one byte at a seam. Both sides still look periodic in isolation.
    # The seam also falls exactly between two separate documents.
    for period in (1, 2, 3, 4, 5, 7, 8, 15, 16, 17, 31, 32, 33):
        tile = bytes(rng.sample(range(254), period))
        run = (tile * (769 // period + 1))[:769]
        cut = 320 + rng.randrange(period)
        extra = run[cut - 1:cut] if period > 1 else b"\xff"
        shifted = run[:cut] + extra + run[cut:]
        seam = shifted[cut - 1:cut + 1]
        long = shifted[cut - 256:cut + 256]
        files = (run, shifted[:cut], shifted[cut:], b"", shifted)
        words = (tile, run[1:129], seam, long, long[:-1] + b"\xfe", seam)
        yield files, words

    # Every aligned repetition falls one byte short. A complete periodic
    # term starts one byte out of phase, between two separator bytes.
    for period in (2, 3, 5, 7, 11, 17):
        tile = bytes(rng.sample(range(254), period))
        word = tile * (192 // period)
        near = word[:-1] + b"\xff"
        stream = near * 3 + b"\xfe" + word + b"\xfe" + near * 3
        files = (near * 2, stream)
        words = (tile, word, word[1:] + word[:1], near, word + tile, word)
        yield files, words

    # One altered byte at the first or last position of a long search term.
    # Put that term flush against the corresponding end of the document.
    for width in (31, 32, 63, 64, 127, 128, 255, 256, 511, 512, 1023, 1024):
        tile = bytes((0, 10, 255, rng.randrange(1, 254)))
        run = (tile * width)[:3 * width]
        if width % 2:
            edited = b"\xfe" + run[1:]
            word = edited[:width]
        else:
            edited = run[:-1] + b"\xfe"
            word = edited[-width:]
        split = rng.randrange(1, width)
        files = (word[:split], word[split:], run, edited)
        words = (word, word[:-1], word[1:], run[:width], word)
        yield files, words

    # All 256 possible last bytes follow the same repeated prefix.
    # Vary the bit position of the sole exceptional ending in the longest file.
    for bit in (0, 31, 32, 63, 64, 127, 128, 255):
        size = 8200 if bit == 255 else 512
        phase = rng.randrange(3)
        run = (b"\xff\x00\n" * (size // 3 + 2))[phase:phase + size]
        prefix = run[-16:-1]
        other = list(range(254)) + [255]
        rng.shuffle(other)
        other.insert(bit, 254)
        words = tuple(prefix + bytes((last,)) for last in other)
        files = [run[:i] for i in range(63)]
        files.insert(bit % 64, run[:-1] + b"\xfe")
        yield tuple(files), words
