"""Probe literal matching just below, at and above a 96-byte cutoff.

A short-key index can drop a final byte or lose an alignment when a term
changes length. Matched records, fragments split across files and nested
terms exercise both sides of the cutoff. Repeated queries cross bitmap
word boundaries. Periodic runs force many similar candidate windows.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    alphabet = b"\x00" + bytes(range(32, 127))
    stem = bytes(rng.choice(alphabet) for _ in range(97))
    tags = rng.sample(range(128, 254), 96)
    order = list(range(len(tags) - 1))
    rng.shuffle(order)

    # Keep the same tags and record order as the width changes. A tag
    # distinguishes the first, middle or last byte of an otherwise common key.
    for width in (95, 96, 97):
        words = []
        for i, tag in enumerate(tags):
            pos = (0, 47, width - 1)[i % 3]
            words.append(stem[:pos] + bytes((tag,)) + stem[pos + 1:width])
        files = []
        for j in range(6):
            gap = b"\xfe" * (1 + j % 3)
            body = gap.join(words[order[(17 * j + k) % len(order)]] for k in range(48))
            # Only concatenation across a pair of files completes the last key.
            cut = (1, 47, width - 1)[j // 2]
            if j % 2:
                files.append(words[-1][cut:] + gap + body)
            else:
                files.append(body + gap + words[-1][:cut])
        yield tuple(files), tuple(words)

    # Five nested prefixes, then five nested suffixes. Each file rotates
    # the longest member present for each family. One family stays absent.
    for direction in (1, -1):
        chains = []
        for i in range(64):
            body = bytes(rng.choice(alphabet) for _ in range(92))
            key = bytes((255, 32 + i)) + body + b"\x00\x80\x00\x81"
            chains.append([key[:n][::direction] for n in range(94, 99)])
        files = [b"\xfe".join(chains[i][(i + j) % 5] for i in range(63))
                 for j in range(5)]
        files.extend((chains[2][2], b"", chains[2][2][1:]))
        words = [term for chain in chains for term in chain]
        rng.shuffle(words)
        for boundary, member in ((63, 1), (127, 2), (255, 3)):
            words[boundary:boundary] = [chains[0][member]] * 2
        if direction == -1:
            words.extend((b"\x00", b"\xff", b"\x01", b"\x80\x00", b"\x00\x80\x00"))
        yield tuple(files), tuple(words)

    # Move one different byte through every position, including both ends.
    x, y = (bytes((b,)) for b in rng.sample(alphabet, 2))
    files = tuple((x * gap + y) * 64 + x * gap
                  for gap in (31, 47, 48, 94, 95, 96, 97))
    words = [x * i + y + x * (n - i - 1)
             for n in (95, 96, 97) for i in range(n)]
    words.extend(x * n for n in range(94, 99))
    long_key = ((x * 95 + y) * 11)[:1024]
    words.extend((y + y, long_key, long_key[:-1] + y))
    rng.shuffle(words)
    yield files, tuple(words)
