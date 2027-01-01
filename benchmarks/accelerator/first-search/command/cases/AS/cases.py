"""Literal searches with many possible starts for one adjacent byte pair."""

from random import Random


def cases(seed):
    rng = Random(seed)
    a, b = bytes([rng.randrange(128, 256)]), b"\0"

    if rng.randrange(2):
        a, b = b, a

    def run(left, right):
        return a * left + b * right

    def splits(width):
        return tuple(run(i, width - i) for i in range(1, width))

    # Every split fits once, then a long series falls one byte short.
    words = splits(65)
    files = (run(64, 64), b"", run(33, 31) * 400 + words[28], words[0] + words[-1])
    yield files, words + (run(65, 1), words[28])

    # All offsets straddle file boundaries. Only occasional complete
    # runs within the second half of a pair have the required length.
    files = []
    for i in range(1, 97):
        files.extend((a * i, b * (97 - i) + run(48, 49 if i % 17 == 0 else 48)))
    yield tuple(files), splits(97) + (a, b, a + b)

    # One boundary can satisfy a rectangle of nested prefixes and suffixes.
    words = tuple(run(i, j) for i in range(1, 26) for j in range(1, 26))
    diagonal = b"".join(splits(26))
    files = (run(25, 25), diagonal * 32, run(9, 20), run(25, 25))
    yield files, words + (a, b, words[0], words[-1], run(26, 1)) * 3

    # A few early matches, dense failed probes, and a final match at EOF.
    words = splits(256)
    probes = run(170, 85) + run(6, 5) * 20
    heavy = words[0] + words[127] + probes * 130 + words[-1]
    yield (heavy, words[127], words[-1], words[0]), words + (words[127],)

    # Maximum-length words with anchors at the edges and near the middle.
    cuts = [1, 2, 3, 511, 512, 513, 1022, 1023]
    cuts += rng.sample(range(4, 511), 28) + rng.sample(range(514, 1022), 28)
    words = tuple(run(i, 1024 - i) for i in cuts)
    full = b * 63 + run(512, 511) * 63 + words[4]
    yield (full, words[0], words[7], words[7][:-1], b), words

    # The same pair appears twice in each word at two different offsets.
    words = tuple(a * i + b + a + b * (128 - i) for i in range(1, 128))
    short = a * 64 + b + a + b * 63
    yield (run(129, 129), short * 200 + words[63], words[-1], words[0]), words

    # Separate CR and LF are common before a dense burst of actual CRLF.
    words = tuple(a * i + b"\r\n" + b * (127 - i) for i in range(1, 127))
    decoys = (a * 8 + b"\r!!\n" + b * 8) * 600
    burst = (a * 63 + b"\r\n" + b * 63) * 180
    yield (decoys, words[2], burst + words[1], words[-1], words[2]), words

    # Preserve both runs but corrupt the opening or closing delimiter.
    order = list(splits(96))
    rng.shuffle(order)
    words = tuple(b"\n" + w + b"\n" for w in order)
    files = tuple(
        b"!" + w[1:] + (w[:-1] + b"!") * 2 + words[i % 7]
        for i, w in enumerate(words)
    )
    yield files, words
