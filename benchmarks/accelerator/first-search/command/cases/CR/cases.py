"""Near-identical byte strings that differ at or just beside a central seam."""

from random import Random


def _batch(files, words):
    # Repeat a term across bit positions 63 and 64 where possible.
    queries = words[:63] + [words[0], words[0]] + words[63:]
    queries.extend((b"\x00", b"\xff", words[0]))
    return tuple(files) + (b"", files[0]), tuple(queries)


def cases(seed):
    rng = Random(seed)
    tags = [bytes((v,)) for v in rng.sample(range(1, 255), 16)]
    a, b = b"\x00", b"\xff"
    x, y = tags[:2]

    # Move a single marker one byte at a time without changing the width.
    words = [a * i + x + b * (128 - i) for i in range(1, 128)]
    yield _batch([words[i] * 40 for i in (62, 63, 64, 0, 126, 63)], words)

    # The same outer pairs frame every combination of two central bytes.
    left, right = (a + x) * 16, (y + b) * 16
    words = [left + u + v + right for u in tags for v in tags]
    files = [b"".join(words[j::16]) * 2 for j in (0, 1, 3, 15, 2, 8, 14, 9, 0)]
    yield _batch(files, words)

    # Shortening the left arm lengthens the right one by the same amount.
    widths = (15, 16, 17, 31, 32, 33, 63, 64, 65)
    words = [a * i + x + y + b * j for i in widths for j in widths]
    yield _batch([(a * i + x + y + b * (79 - i)) * 32 for i in widths], words)

    # Split maximum-length terms before, inside or after the marker pair.
    words = [a * (481 + i) + x + y + b * (541 - i) for i in range(60)]
    files = [words[0], words[-1]]
    for i in range(20, 41):
        cut = 481 + i + i % 3
        files.extend((b * 544 + words[i][:cut], words[i][cut:] + a * 544))
    yield _batch(files, words)

    # The long document ends with a full term after many false starts.
    words = [a * 48 + x + a * i + y + a * (128 - i) for i in range(96)]
    noise = (a * 48 + x + a * 127 + y + a * 128) * 150
    yield _batch([words[0], noise + words[47], words[0] + words[-1], words[47]], words)

    # Nested prefixes and suffixes share both central bytes.
    words = [a * i + x + y + b * 64 for i in range(1, 130)]
    words += [a * 64 + x + y + b * i for i in range(1, 130)]
    files = [(a * i + x + y + b * i) * 36 for i in (64, 127, 1, 63, 126, 65)]
    yield _batch(files, words)

    # Position the middle of a match on either side of block boundaries.
    words = [left + u * k + right for u in tags for k in (2, 3)]
    offsets = [edge + delta for edge in (64, 128, 4096, 8192) for delta in (-1, 0, 1)]
    files = [a * (pos - len(left)) + words[i] + b * 31 for i, pos in enumerate(offsets)]
    yield _batch(files, words)

    # Reuse one previous marker triple on every change of document.
    words = [
        a * 15 + u + v + w + b * 15
        for u in tags[:10] for v in tags[:8] for w in tags[:8]
    ][:635]
    files = [words[i] + words[-1 - i] + words[i - 1] for i in range(190)]
    yield _batch(files, words)
