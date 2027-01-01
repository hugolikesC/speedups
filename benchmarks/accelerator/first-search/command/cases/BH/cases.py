"""Every matching literal has duplicate positions, even in sparsely matching rows."""

from random import Random


def cases(seed):
    rng = Random(seed)
    a, b, c = (bytes([v]) for v in rng.sample(range(1, 255), 3))

    def shuffled(words):
        rng.shuffle(words)
        return tuple(words)

    # A single byte controls a contiguous run of 513 answer bits.
    pad = a * 128
    files = (b"", b"\0" + pad, pad, pad + b"\0") * 48
    misses = tuple(a * i + b"\0\0" for i in range(126))
    yield files, (b"\0",) * 513 + (b"\xff",) + misses

    # Many overlapping matches, then rows with just one eligible pair.
    pair, reverse = a + b, b + a
    files = (pair * 32768, a * 512, reverse * 5000, pair, reverse, b"", pair)
    hits = [pair, reverse, pair + a, reverse + b] * 8
    yield files, shuffled(hits + [pair * i + b for i in range(1, 33)])

    # Every adjacent pair of each impossible alternating word occurs frequently.
    # Some matches precede the dense region, others occur only after it.
    dense = (a + a + b) * 7800
    files = (c + dense + b, dense + c, b + c, dense, pair, c + dense + b)
    misses = [pair * i + a + a for i in range(2, 130)]
    yield files, shuffled([c + a, b + b, b + c, a + a + b] * 33 + misses)

    # Equal-length candidates differ only in the position of one byte.
    needle = a * 511 + b + a * 512
    fill = c * 6200
    files = (needle + fill, fill + needle, needle[:512], needle[512:], fill, needle)
    offsets = rng.sample([i for i in range(1024) if i != 511], 48)
    misses = [a * i + b + a * (1023 - i) for i in offsets]
    yield files, shuffled([needle] * 16 + misses)

    # Matching prefixes and suffixes never license a hit across a file boundary.
    left, right = a * 384 + b, c + a * 384
    files = (left, right, left, b"", right, right, left, b"") * 10
    misses = [a * i + b + c + a * i for i in range(33)]
    yield files, shuffled([pair, c + a] * 16 + misses)

    # Every byte occurs. A skipped byte distinguishes the near misses.
    cycle = bytes(range(256))
    files = (cycle, cycle * 100, cycle[128:], b"", cycle[:128], cycle * 4)
    hits = [b"\xff\0", b"\0", cycle[128:], cycle, cycle * 2]
    misses = [cycle[i:i+16] + cycle[i+17:i+33] for i in range(72)]
    yield files, shuffled(hits * 11 + misses)

    # One end position can complete many suffixes. Vary which ones survive.
    files = tuple(c * 400 + a * i + b for i in range(65))
    files += (a * 64 + b, b"", a * 64 + b)
    hits = [a * i + b for i in range(65)]
    yield files, shuffled(hits * 3 + [a * i + b + a for i in range(61)])

    # Neighbouring rows share just one identifier. Mix in many permanent misses.
    tags = [b"[" + bytes([i]) + b"]" for i in range(256)]
    files = tuple(tags[i] * 32 + tags[(i + 1) % 128] * 32 for i in range(128))
    yield files, shuffled(tags[:128] * 3 + tags[128:])
