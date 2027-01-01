"""A short hit must leave longer candidates active and set every duplicate bit.

The short literal can start, end or split a longer one. Some documents only
reveal it inside a longer match. Others repeat it before a distinguishing
byte finally arrives, or stop just before that byte at a file boundary.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    stem = bytes(rng.sample(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ", 3))
    codes = [f"{i:03d}".encode("ascii") for i in range(192)]
    rng.shuffle(codes)

    # Repeated false starts precede a few complete tags. The short tag also
    # occupies slots on opposite sides of a bitmap word boundary.
    tags = tuple(stem + code + b";" for code in codes[:128])
    schedule = rng.sample(tags, 96)
    files = tuple(
        b"." * (i % 3) + (stem + b"-/") * 480 + b"|".join(schedule[i::12])
        for i in range(12)
    )
    yield files, tags[:63] + (stem, stem) + tags[63:] + (stem,)

    # Both short suffixes finish on the same byte as a full tag.
    tails = tuple(code + b":" + stem for code in codes)
    files = tuple(
        b"~" * i + (b"|".join(tails[i:144:9]) + b"|") * 32 + tails[144 + i][:-1]
        for i in range(9)
    )
    yield files, tuple(rng.sample(tails, len(tails))) + (stem, stem[-2:])

    # Every left and right code occurs, but their pairings change by document.
    grid = tuple(a + stem + b for a in codes[:32] for b in codes[:32])
    pages = []
    for shift in rng.sample(range(32), 12):
        band = b"|".join(grid[32 * i + (i + shift) % 32] for i in range(32))
        pages.append((stem + b"|" + band + b"\n") * 10 + grid[32 * shift + 31])
    yield tuple(pages), (stem,) + grid + (stem,)

    # A single byte has many overlapping extensions with different cutoffs.
    unit = bytes([rng.randrange(128, 256)])
    limits = [1, 2, 31, 63, 64, 65, 127, 128, 129, 191, 192, 193, 255, 256, 257, 319, 320]
    rng.shuffle(limits)
    files = tuple((unit * n + b".") * (2400 // (n + 1)) + unit * n for n in limits)
    runs = tuple(unit * n for n in range(320, 0, -1))
    yield files + (b"",), (unit,) + runs + (unit * 321, unit)

    # A shared binary separator has equal neighbors only near the end.
    alphabet = [bytes([i]) for i in range(1, 255) if i not in (10, 13)]
    rng.shuffle(alphabet)
    sep = b"\x00\xff"
    left = tuple(c + sep for c in alphabet)
    right = tuple(sep + c for c in alphabet)
    twins = tuple(c + sep + c for c in alphabet)
    files = tuple(
        b"".join(left[i:] + left[:i]) * 8 + left[i] * 2
        for i in rng.sample(range(len(left)), 8)
    )
    yield files, (sep,) + left + right + twins + (sep,)

    # The maximum-width alternatives differ at their last byte. A final
    # would-be extension is split between two separate documents.
    spine = b"%" + bytes(rng.choices(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=1022))
    middle = spine[507:515]
    variants = tuple(spine + c for c in alphabet[:60])
    endings = rng.sample(variants, 13)
    files = tuple(
        b"." * (i % 3) + middle + (spine + b"\xff") * 2 + endings[i]
        for i in range(12)
    )
    yield files + (spine, endings[-1][-1:]), (middle, spine) + variants + (middle,)
