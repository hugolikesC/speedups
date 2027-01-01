"""Literal searches over permutations of the complete byte alphabet."""

from random import Random


def cases(seed):
    rng = Random(seed)
    values = list(range(256))
    rng.shuffle(values)
    alphabet = bytes(values)
    singles = tuple(bytes([v]) for v in values)

    # Empty collections, empty rows and output widths around 64-bit boundaries.
    yield (), singles
    yield (b"",) * 64, singles
    for n in (1, 2, 63, 64, 65, 127, 128, 129, 191, 192, 193, 255, 256):
        files = (
            alphabet[:n], b"", alphabet[n:], alphabet[::2],
            alphabet[1::2], alphabet[::-1],
        )
        yield files, singles[:n]

    # Move four-byte file boundaries through every phase of a cycle.
    cycle = alphabet * 2
    adjacent = tuple(cycle[i:i + 2] for i in range(256))
    for phase in range(4):
        files = tuple(cycle[i:i + 4] for i in range(phase, phase + 256, 4))
        yield files, adjacent

    # Alternate steps d and 1-d modulo 256. Even d covers all even
    # differences, and the return steps cover every odd difference.
    # Each of the 65536 ordered pairs occurs once across the slices.
    stream = bytearray()
    for d in range(0, 256, 2):
        for i, first in enumerate(values):
            stream.extend((first, values[(i + d) % 256]))
    stream.append(values[0])
    data = bytes(stream)
    for start in range(0, 65536, 8192):
        offsets = [0, 8191] + rng.sample(range(1, 8191), 126)
        offsets += rng.sample(range(8192, 16384), 128)
        rng.shuffle(offsets)
        positions = [(start + offset) % 65536 for offset in offsets]
        yield (data[start:start + 8193],), tuple(data[i:i + 2] for i in positions)

    # All 256 continuations of a shared prefix, suffix or both.
    tag = b"\x00\xfftag:\n"
    for left, right in ((tag, b""), (b"", tag), (tag, tag[::-1])):
        labels = tuple(left + symbol + right for symbol in singles)
        shards = tuple(b"".join(labels[i::4]) for i in range(4))
        yield shards + (b"".join(reversed(labels)),), labels

    # Flip a single high bit inside long literals. Put the same term
    # at indices 0 and 64 and split a copy between two documents.
    for n in (255, 256, 257, 511, 512, 513, 1023, 1024):
        start = rng.randrange(256)
        term = (alphabet * 5)[start:start + n]
        pivot = n // 2
        other = term[:pivot] + bytes([term[pivot] ^ 128]) + term[pivot + 1:]
        files = (
            singles[start - 1], term[:pivot], term[pivot:], term, other, term[::-1],
        )
        words = (term, other) + singles[:62] + (term, term[:-1], term[1:])
        yield files, words

    # Repeated overlapping windows at the document and term-byte limits.
    yield ((alphabet * 33)[:8200],), tuple(cycle[i:i + 64] for i in range(256))
