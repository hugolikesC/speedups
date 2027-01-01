"""Zero padding interrupted by FF makes many different terms look alike.

A short window can agree even when the last byte differs. Moving the true
match among offsets and file ends exposes skipped alignments. Repeating a
file after a dense run checks that a change of matcher preserves all bits.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    z, ff = b"\x00", b"\xff"

    # Only the final window has enough zeros on both sides of the separator.
    words = tuple(z * i + ff + z * (130 - i) for i in range(2, 129))
    bulk = (z * 64 + ff) * 96 + ff
    picks = [0, 126] + rng.sample(range(1, 126), 4)
    files = tuple(ff * (i % 3) + bulk + words[p] for i, p in enumerate(picks))
    yield files, words + (words[0], words[-1], words[0])

    # Each distinct tag occurs in a near match with a damaged final byte.
    tags = rng.sample(range(14, 255), 150)
    words = tuple(z * 23 + ff + bytes([tag]) + (z + ff) * 11 for tag in tags)
    damaged = b"".join(w[:-1] + z for w in words)
    files = tuple(z * i + damaged + w for i, w in enumerate(rng.sample(words, 6)))
    yield files, words

    # Split maximum-length terms on either side of their sole nonzero byte.
    positions = rng.sample(range(640, 1023), 60)
    words = tuple(z * i + ff + z * (1023 - i) for i in positions)
    parts = []
    for i, pos in enumerate(positions[:25]):
        cut = (pos - 1, pos, pos + 1, 1023)[i % 4]
        parts.extend((words[i][:cut], words[i][cut:]))
    files = tuple(parts) + (b"", words[25], z * 8000, words[-1])
    yield files, words + (words[0], words[-1])

    # Fill all result words with interleaved hits, misses and truncated pairs.
    codes = [bytes([n]) for n in rng.sample(range(14, 255), 64)]
    pairs = tuple(z * 7 + ff + a + ff + b for a in codes for b in codes)
    even = b"".join(pairs[::2])
    odd = b"".join(pairs[1::4])
    partial = b"".join(w[:-1] for w in pairs[3::4])
    yield (even, odd, b"", partial, even), (z, ff) + pairs[:-4] + (pairs[0], pairs[3])

    # Every short window recurs. Only certain run lengths fit the middle gap.
    runs = rng.sample(range(4, 12), 8)
    words = tuple(z * i + ff + z * j + ff + z * k
                  for i in runs for j in runs for k in runs)
    widths = (runs[0], 13, runs[1], runs[2], 13, runs[3], runs[0])
    files = tuple((z * width + ff) * 700 for width in widths)
    yield files, words + (words[0],)

    # Both phases of alternating bytes, including single bytes and odd tails.
    stripe = (z + ff) * 129
    words = tuple(stripe[p:p + n] for n in range(1, 193) for p in (0, 1))
    lengths = rng.sample(range(1, 258), 63)
    files = tuple(z * 512 + stripe[i % 2:i % 2 + n] for i, n in enumerate(lengths))
    yield (b"",) + files, words + (ff * 2, z * 512, ff, z)
