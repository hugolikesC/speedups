"""Mix single-byte queries with duplicate longer words in binary documents."""

from random import Random


def cases(seed):
    rng = Random(seed)
    row = bytes(range(256))
    middle = list(range(1, 255))
    rng.shuffle(middle)
    table = bytes([0, *middle, 255])

    def mix(files, patterns):
        # Relabel bytes consistently, keeping NUL and 255 at the extremes.
        # No document contains the alternating marker, even across runs.
        words = [bytes([b]) for b in row + bytes([0, 1, 63, 64, 127, 128, 254, 255])]
        words += (patterns + [b"\x00\xff" * 4]) * 2
        rng.shuffle(words)
        return (tuple(f.translate(table) for f in files),
                tuple(w.translate(table) for w in words))

    # Each byte belongs to a single document.
    pairs = [row[i:i + 2] for i in range(0, 256, 2)]
    yield mix([pair * 96 for pair in pairs], [pair * 2 for pair in pairs])

    # Keep cutting through the same long words at a document boundary.
    halves = [row[:128], row[128:]] * 80
    windows = [row[i:i + 16] for i in range(80, 176)]
    # One hit and one miss each have more than 64 separate result bits.
    yield mix(halves, windows + [windows[0], windows[40]] * 32)

    # Every adjacent pair occurs frequently, but the last three bytes break
    # the period. A full hit also completes a chain of shorter suffixes.
    period = b"\x00\x00\x01"
    near = [period * k + b"\x00\x01\x00" for k in range(1, 65)]
    early = near[8] + b"\x02" + period * 14000
    late = period * 6000 + b"\x02" + near[21]
    docs = [row, early, near[-1], b"", late, period * 4000, near[-1]]
    yield mix(docs, near + [b"\x00", b"\x01"] * 32)

    # Shrink a run by one byte across several exact length thresholds.
    lengths = [*range(2, 18), 31, 32, 33, 63, 64, 65, 127, 128, 129,
               255, 256, 257, 511, 512, 513, 1023, 1024]
    runs = [b"\xff" * size for size in lengths]
    yield mix([row, b"", b"\xff" * 65536, *reversed(runs), b""], runs)

    # A missing singleton creates exactly one new neighboring pair.
    gaps = range(1, 161)
    yield mix([row[:i] + row[i + 1:] for i in gaps],
              [bytes([i - 1, i + 1]) for i in gaps])

    # Words wrap within one direction only. Both files contain every byte.
    directions = (row, row[::-1])
    wraps = [r[-k:] + r[:3] for r in directions for k in range(1, 65)]
    yield mix([r * 160 for r in directions], wraps)

    # At both count limits, a single byte cannot complete a two-byte word.
    tiny = [bytes([i]) for i in range(187)]
    yield mix([*tiny, row * 90, b"", row[::-1], b"", row],
              [row[i:i + 2] for i in range(187)])

    # Full pages match exactly, while short words straddle independent pages.
    # Each page starts with a unique tag excluded from its random body.
    pages = [bytes([i]) + bytes(rng.randrange(32, 255) for _ in range(1023))
             for i in range(32)]
    seams = [a[-8:] + b[:8] for a, b in zip(pages, pages[1:])]
    yield mix([row, *pages], pages[:-1] + seams)
