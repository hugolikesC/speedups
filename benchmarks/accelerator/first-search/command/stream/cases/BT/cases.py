"""Common two-byte endings make poor evidence for a complete match.

Some terms differ only in case, run length or the spacing of two interior
marks. Even identical sets of three-byte windows can hide those differences.
Shared boundary bytes, clipped records and duplicates test whether the search
keeps the right starts, file boundaries and query positions.
"""

from random import Random


def cases(seed):
    rng = Random(seed)

    # Five-byte tags move through every alignment. Case changes only inside.
    letters = rng.sample(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ", 12)
    tags = [b"[" + bytes((a, b)) + b":]" for a in letters for b in letters]
    rng.shuffle(tags)
    pool = tags[::2] + [tag.lower() for tag in tags[1::2]]
    files = tuple(
        b"." * (i % 3) + b"".join(rng.choices(pool, k=700)) + tags[2 * i]
        for i in range(8)
    )
    rng.shuffle(tags)
    yield files, tuple(tags)

    # Each closing zero also starts the next term. Output includes suffixes.
    fill = bytes([rng.randrange(128, 255)])
    runs = [b"\x00" + fill * i + b"\xff\x00" for i in range(1, 97)]
    rng.shuffle(runs)
    files = tuple(
        b"\x00" + b"".join(w[1:] for w in rng.sample(runs[:80], 60))
        for _ in range(13)
    )
    yield files, tuple(runs + [runs[0], runs[63], b"\xff\x00", b"\x00"])

    # One number would match at every possible cut if files were joined.
    numbers = [b"R/%05d;|" % n for n in rng.sample(range(100000), 384)]
    split = numbers[-1]
    pages = []
    for cut in range(1, len(split)):
        block = b"\n".join(numbers[cut:cut + 350])
        pages.extend((block + split[:cut], split[cut:] + block))
    yield tuple(pages), tuple(numbers + [numbers[64], split])

    # A central marker moves in otherwise uniform 1024-byte terms. Two
    # clipped near matches surround each intact term on separate lines.
    wide = [
        b"A" * i + b"B" + b"A" * (1021 - i) + b"##"
        for i in rng.sample(range(440, 581), 60)
    ]
    files = tuple(
        w[1:] + b"\n" + wide[i] + b"\n" + w[:-1]
        for i, w in enumerate(wide[40:])
    )
    rng.shuffle(wide)
    yield (b"",) + files, tuple(wide)

    # All twelve-bit strings except one occur, with the same delimiters.
    labels = [b"(" + format(n, "012b").encode("ascii") + b")!" for n in range(4096)]
    rng.shuffle(labels)
    omit = rng.choice((0, 63, 64, 127, 128, 4094, 4095))
    present = labels[:omit] + labels[omit + 1:]
    rng.shuffle(present)
    yield (b".".join(present),), tuple(labels)

    # Preserve an early hit if a burst of similar candidates forces a
    # change of matcher. A later file repeats a different spacing.
    lead = b"a" + b"p" * 63 + b"\x00\xff"
    waves = [
        b"a" * i + b"X" + b"a" * (j - i - 1) + b"Y" + b"a" * (63 - j) + b"\x00\xff"
        for i in range(6, 30) for j in range(35, 59)
    ]
    rng.shuffle(waves)
    files = (
        lead + b"q" * 8000 + b"\n".join(waves[:420]) + b"\x00",
        waves[420] * 127, b"", b"q" * 4095 + waves[0] + waves[1],
    )
    yield files, (lead, *waves, waves[0], waves[-1], b"aa\x00\xff", b"\x00\xff", lead)
