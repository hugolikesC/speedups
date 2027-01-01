"""Mix repeated one-byte queries with long literals and close misses.

Separate handling of individual bytes can misplace duplicate bits. A switch
of search method can lose earlier hits or carry a partial match into another
file. The rows below vary the matching subset and the final alignment.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    alphabet = bytes(i for i in range(255) if i not in (10, 13))
    singles = [bytes([i]) for i in alphabet]
    rng.shuffle(singles)

    def noise(n):
        return bytes(rng.choices(alphabet, k=n))

    def mix(terms, long):
        # No document contains byte 255. Scatter repeated queries across bits.
        words = list(terms) + [long, long[:1], long[-1:], b"\xff"] * 2
        rng.shuffle(words)
        return tuple(words)

    block = noise(1024)

    # Copies of the longest term on both sides of several bitmap boundaries.
    words = [singles[i % len(singles)] for i in range(4096)]
    for pos in (0, 63, 64, 127, 128, 1023, 1024, 2047, 2048, 4095):
        words[pos] = block
    words[1] = words[-2] = b"\xff"
    files = (b"", block, block[:512], block[512:]) + tuple(noise(480) for _ in range(60))
    yield files, tuple(words)

    # Many duplicate suffixes end at the same byte, including the last byte.
    suffixes = [block[-k:] for k in range(2, 188)]
    files = tuple(noise(270) + block[-k:] for k in range(1, 1001, 25))
    yield (block, b"") + files, mix(suffixes * 2, block)

    # Long common prefix. One omitted ending follows it in the next file.
    prefix = block[:-1]
    variants = [prefix + b for b in singles[:48]]
    files = tuple(noise(i % 3) + word for i, word in enumerate(variants[::2]))
    yield (prefix, singles[1]) + files, mix(variants + variants[:8], variants[0])

    # Near matches have an extra byte inside a repeating unit. Several are
    # present in isolation after a document with many failed comparisons.
    a, b = singles[:2]
    dense = (a + b) * 16384
    periodic = [dense[:k] for k in range(7, 93)]
    shifted = [w + a + w for w in periodic]
    files = (dense, b"\r\n".join(shifted[::8]), b"", dense[1:4097])
    yield files, mix(periodic + shifted + shifted[:17], dense[:1024])

    # Matching the low seven bits is insufficient. Two-byte prefixes also
    # occur as separate terms and recur in the final document.
    lower = [bytes([i]) + a + b for i in range(32, 127)]
    upper = [bytes([i + 128]) + a + b for i in range(32, 127)]
    pairs = [w[:2] for w in lower + upper]
    files = (b"\n".join(lower) * 36, block, b"\r".join(upper) * 36, b"".join(pairs))
    yield files, mix(lower + upper + pairs * 2 + singles, block)

    # Short keys of different lengths begin or end exactly at file edges.
    keys = [tag + block[:4 + i % 5] for i, tag in enumerate(singles[:128])]
    files = tuple(keys[i] + noise(512 + i % 7) + keys[-i - 1] for i in range(57))
    words = keys * 9 + singles * 2 + [block[:-1] + b"\xff"] * 3
    yield files + (block, b"", block[1:]), mix(words, block)
