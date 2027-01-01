"""Search terms cut from opposite sides of document boundaries."""

from random import Random


def _batch(rows, extra=()):
    files = tuple(rows)
    # Keep empty files in the input, but take cuts on either side of them.
    parts = [row for row in files if row]
    terms = []
    for j in range(64):
        i = j % (len(parts) - 1)
        width = 2 * j + 1
        left = parts[i][-width:]
        right = parts[i + 1][:width]
        # The two pieces have real hits. Joining them may invent a match.
        terms.extend((left + right, left, right, left[-1:] + right))
    terms.extend(extra)
    return files, tuple(terms + terms[:4])


def cases(seed):
    rng = Random(seed)

    def payload(size):
        return bytes(rng.randrange(1, 255) for _ in range(size))

    # Neither endpoint byte occurs inside a payload.
    rows = [b"\x00" + payload(rng.randint(190, 310)) + b"\xff" for _ in range(96)]
    yield _batch(rows)

    # Two single-byte documents separated by an empty one.
    fragments = []
    for _ in range(48):
        fragments.extend((b"\x00", payload(400), b"\xff", b""))
    yield _batch(fragments, (b"\xff\x00", b"\xff\x00" + fragments[5][:12]))

    # All bytes exist in every file. Only a join wraps the byte sequence.
    alphabet = bytes(range(256))
    yield _batch([alphabet] * 96, (bytes([v]) for v in alphabet))

    # A run one byte longer than the longest row cannot be a real hit.
    mark = bytes([rng.randrange(256)])
    runs = [mark * rng.randint(160, 199) for _ in range(127)]
    yield _batch(runs + [mark * 200], (mark * k for k in range(198, 205)))

    # Every adjacent pair of the false four-byte run is common throughout.
    dense = b"bbaa" * 97 + b"bb"
    # A short row really does have three b's before and after dense rows.
    blocks = ([b"bbb"] + [dense] * 30) * 2 + [b"bbb"]
    yield _batch(blocks, (b"bbb", b"bbbb", b"bbaa" * 96, b"bbb"))

    # Some of the apparent matches are real in two later documents only.
    mixed = []
    for a, b in zip(rows[::2], rows[1::2]):
        sample = a[-64:] + b[:64]
        mixed.extend((a, b, sample, sample))
    yield _batch(mixed)

    # Each price row ends partway through a three-byte currency symbol.
    prices = [b"\x82\xac" + b" 12.50 " * 32 + b"\xe2" for _ in range(90)]
    yield _batch(prices, (b"\xe2\x82\xac", b"\xe2\x82", b"\x82\xac"))

    # One orientation exists at full length, the other stops one byte shy.
    a = b"a" * 511 + b"x"
    b = b"y" + b"b" * 511
    yield _batch([a, b, a + b[:-1], b + a] * 12,
                 (a + b, b + a, a + b[:-1], a + b))
