"""Search rows that repeatedly remove different parts of a shared term list."""

from random import Random


def cases(seed):
    rng = Random(seed)
    a, b = (bytes([v]) for v in rng.sample(range(128, 254), 2))
    absent = b"\xff\xff"

    # All longer terms have the same pair. Interleave their lengths.
    runs = tuple(a * k for k in range(2, 131))
    sizes = (130, 1, 65, 64, 129, 2, 66, 3) * 12
    files = tuple((a * k).ljust(256, b"\x00") for k in sizes)
    yield files, runs[::2] + runs[1::2] + (a, absent)

    # A one-byte shift changes which of two overlapping runs fits exactly.
    pairs = (a + b, b + a)
    words = tuple(pair * k for k in range(1, 116) for pair in pairs)
    sizes = (115, 115, 32, 32, 1, 1, 64, 64) * 8
    files = tuple((pairs[i % 2] * k).rjust(384, b"\n") for i, k in enumerate(sizes))
    yield files, words + (absent,)

    # Place a single marker among identical bytes. The two run lengths
    # select a contiguous interval of marker positions in the vocabulary.
    for width, end, copies in ((128, 128, 9), (1023, 62, 3)):
        offsets = [i * width // end for i in range(end + 1)]
        words = [a * k + b + a * (width - k) for k in offsets]
        if width > 128:
            rng.shuffle(words)
        mid = end // 2
        intervals = ((0, end), (0, mid), (mid + 1, end), (0, 0),
                     (1, end - 1), (end, end), (mid, mid), (end, 0))
        files = []
        for low, high in intervals * copies:
            row = a * offsets[high] + b + a * (width - offsets[low])
            files.append(row.ljust(300, b"\x00"))
        yield tuple(files), tuple(words) + (absent,)

    # Each equal-length label contains all four binary digit pairs.
    # Move one label per row from the front to the back in reverse order.
    keys = tuple(f"00110{i:07b}".encode("ascii") for i in rng.sample(range(128), 96))
    front = tuple(key.ljust(128, b"\x00") for key in keys)
    back = tuple(key.rjust(128, b"\n") for key in reversed(keys))
    yield front + back, keys + (absent,)

    # Alternate complementary groups, all labels, then an empty row.
    groups = (keys[::2], keys[1::2], keys, (), keys[:17], keys[17:])
    files = tuple(b"\x00".join(group) for group in groups) * 6
    yield files, keys + keys[::-1] + keys[::3] + (absent,)

    # Some suffixes appear before a long stretch of near misses. Others
    # first appear at the very end or need a byte in the following row.
    suffixes = tuple(a * k + b for k in range(1, 181))
    busy = a * 17 + b + (a + b) * 32000 + a * 180 + b
    files = (a * 80 + b, b"", busy, a, a * 180 + b + a, b, busy[:30])
    yield files, suffixes + tuple(w + a for w in suffixes) + (b, absent)

    # Move the document boundary through different labels. Replicate
    # those columns across many output words with two single-byte terms.
    stream = b"|".join(keys)
    cuts = (13 * i + rng.randrange(1, 12) for i in range(0, 96, 3))
    files = tuple(part for cut in cuts for part in (stream[:cut], stream[cut:]))
    yield files, (keys * 7)[:637] + (b"0", b"1", absent)
