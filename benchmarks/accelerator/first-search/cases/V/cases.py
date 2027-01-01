"""Literal searches with shared prefixes, short branches and late differences."""

from random import Random


def cases(seed):
    rng = Random(seed)

    # A term can end at a branch. Split its longer descendants across files.
    stem = b"lot/" + rng.randbytes(2)
    tails = (b"", b"/", b"/A", b"/AA", b"/a", b"/A\x00", b"/A\n", b"/A\xff")
    family = tuple(stem + tail for tail in tails)
    yield (), family
    yield (b"", stem, b"", b"/AA", b"/A\xff"), family
    yield (family[2], family[3], family[2], family[7]), family[::-1]
    yield (b"\n".join(family), stem[:-1], family[5][1:]), family * 3

    # Siblings differ only at the last byte. Repeat terms across bit boundaries.
    sizes = ((1, 8), (2, 13), (3, 63), (4, 64), (5, 65), (7, 127),
             (12, 128), (16, 129), (31, 255), (32, 256))
    for width, count in sizes:
        prefix = rng.randbytes(width)
        words = [prefix + bytes([i]) for i in rng.sample(range(256), count)]
        for boundary in (64, 128, 192):
            if boundary < count:
                words[boundary] = words[boundary - 1]
        middle = words[count // 2]
        subset = b"\x00".join(words[::7])
        files = (b"", prefix, middle[-1:], words[0], words[-1], subset,
                 words[-1] * 12, middle + b"\n" + words[0], subset,
                 b"".join(words[63::64]))
        yield files, tuple(words)

    # Several branches share a stem and the same set of possible endings.
    # Include a repeated stem inside a longer term, with arbitrary separators.
    for branches in (2, 5, 9):
        root = b"bin:" + rng.randbytes(3)
        paths = [root + bytes([label]) for label in rng.sample(range(256), branches)]
        endings = (b"", b"/", b"/A", b"/A1", b"/A2", b"/B", b"\x00", root, root + b"/")
        words = [root] + [path + tail for path in paths for tail in endings]
        rng.shuffle(words)
        files = tuple(path + endings[i] for i, path in enumerate(paths))
        yield files + (root, b"".join(files), b"\n".join(files)), tuple(words)

    # Nested prefixes overlap throughout a periodic input, in shuffled order.
    for size in (17, 33, 63, 65, 96, 127):
        unit = b"\xff\x00" + rng.randbytes(1)
        chain = (unit * size)[:size]
        words = [chain[:i] for i in range(1, size + 1)]
        words.extend((chain + b"!", chain + b"?", chain))
        rng.shuffle(words)
        yield (chain[:-1], chain, unit * size, b"", chain + b"!"), tuple(words)

    # Long identical runs end with one differing byte at an exact length limit.
    for size in (255, 256, 511, 512, 1023, 1024):
        prefix = b"\xff\n\x00" + rng.randbytes(size - 4)
        tails = rng.sample(range(256), 9)
        words = tuple(prefix + bytes([b]) for b in tails[:8])
        other = prefix + bytes([tails[-1]])
        files = (words[0], prefix, words[2][-1:], other * 4 + words[7],
                 words[3] + words[5], b"", other)
        yield files, words

    # Dense runs stress repeated checks, then a late hit and a new document.
    for unit, length in ((b"\x00", 511), (b"Q", 2048), (b"\xff\x00", 4097),
                         (b"\n.,", 8200)):
        run = (unit * length)[:length]
        prefix = unit * 12
        terms = [prefix + bytes([b]) for b in rng.sample(range(256), 62)]
        terms.extend((prefix, prefix + unit, terms[0]))
        late = run[:-len(terms[0])] + terms[0]
        files = (run, late) + (b"",) * 59 + (terms[1], prefix, terms[0])
        yield files, tuple(terms)
