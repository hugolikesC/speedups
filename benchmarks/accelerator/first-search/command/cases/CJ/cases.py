"""Repeated byte records with empty files between neighboring copies."""

from random import Random


def _gaps(parts, empty_first=False):
    pairs = ((b"", part) if empty_first else (part, b"") for part in parts)
    return tuple(doc for pair in pairs for doc in pair)


def cases(seed):
    rng = Random(seed)
    tag = bytes(rng.sample(range(33, 255), 160))
    a, b, zero = tag[:1], tag[1:2], b"\x00"
    prefixes = tuple(tag[:i] for i in range(1, 161))
    suffixes = tuple(tag[-i:] for i in range(1, 161))

    # The same tag at both edges and around word boundaries in 192 files.
    shifts = (0, 1, 7, 8, 15, 16, 31, 32, 63, 64, 127, 128, 255, 256, 511, 608)
    parts = [zero * i + tag + zero * (608 - i) for i in shifts]
    yield _gaps(parts * 6, True), prefixes + (zero, tag, a, b"\xff")

    # Concatenating across an empty file would restore the entire missing tag.
    parts = []
    for i in (1, 2, 7, 8, 15, 16, 31, 32, 63, 64, 79, 80, 127, 128, 158, 159):
        parts.extend((zero * 512 + tag[:i], tag[i:] + zero * 512))
    yield _gaps(parts * 2), prefixes + suffixes + (tag, tag)

    # Dense pairs but few complete matches, between two identical rich files.
    roll = (a * 7 + b) * 4096
    rich = a * 192 + b + a * 192
    parts = [rich, roll, a * 8 + b + a * 8, roll[1:] + a, rich]
    words = tuple(a * i + b + a * i for i in range(1, 241))
    yield _gaps(parts, True), words + (a, b, words[6], words[7], words[191])

    # Moving one different byte changes the longest run on each side.
    cuts = (0, 1, 31, 32, 63, 64, 127, 128, 255, 256, 511, 512, 513, 1022, 1023, 1024)
    parts = [a * i + b + a * (1024 - i) for i in cuts]
    runs = [a * i for i in range(1, 1024, 32)]
    words = tuple(w for run in runs for w in (run, b + run, run + b))
    yield _gaps(parts * 3), words + (a * 1024, b * 2, a * 1024)

    # All byte values appear twice in the query around full-length rotations.
    ring = bytes(rng.sample(range(256), 256))
    windows = tuple((ring * 5)[i:i + 1024] for i in range(0, 256, 8))
    singles = tuple(bytes([v]) for v in ring)
    yield _gaps(windows * 2, True), singles + windows + singles + (ring[:1] * 2,)

    # Two-byte queries run in opposite orders across the maximum term count.
    pairs = tuple(tag[i:i + 1] + tag[j:j + 1] for i in range(10) for j in range(32))
    parts = [zero * k + b"".join(pairs[k % 2::2]) for k in range(16)]
    words = pairs[:-1] + (b"\xff\xff",)
    yield _gaps(parts * 4), words + words[::-1]

    # A maximum-size document between repeated short and single-byte records.
    small = [a, tag, zero * 3 + tag, tag + zero, tag[-1:]] * 8
    longest = zero * (65536 - len(tag)) + tag
    words = tuple(w for i in range(128) for w in (zero * i + tag, tag + zero * i))
    yield _gaps(small + [longest] + small, True), words + (tag, zero, tag + tag)

    # Each rotation breaks a different adjacent pair of lines at the file edge.
    rows = [b"item=" + tag[i:i + 6] + b"\r\n" for i in range(64)]
    parts = [b"".join(rows[i:] + rows[:i]) for i in range(0, 64, 2)]
    joins = tuple(rows[i][-8:] + rows[(i + 1) % 64][:7] for i in range(64))
    yield _gaps(parts * 2), joins + joins[::-1] + (b"\r\n", b"\n", zero)
