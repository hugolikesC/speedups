"""Literal search cases with long equipment reports among tiny status files."""

from random import Random


def cases(seed):
    rng = Random(seed)
    tag = b"\xff%08x\x00\x81" % rng.getrandbits(32)
    report = b"".join(
        b"rack-%03d  fan %04d rpm  vent %02d%%\n" % (i, rng.randrange(2400), rng.randrange(100))
        for i in range(320)
    )
    probes = tuple(b"rack-%03d" % i for i in rng.sample(range(400), 256))
    scraps = [b"", b"", b"", b"\x00", b"\x81", b"\n", b"R", b"\xc3\xa9"] * 8
    rng.shuffle(scraps)
    tiny = tuple(scraps)

    # Empty collections, empty rows, then only very short files.
    yield (), (tag,)
    yield (b"",) * 64, (tag, b"\x00", b"\n") + probes[:62]
    yield tiny, (b"\xc3", b"\xa9", b"\xc3\xa9", tag, b"R", b"\x00")

    # Move the one large report across the output. Repeat its end tags
    # next to bit boundaries, with single-byte searches in alternating sets.
    lengths = (511, 512, 1023, 1024, 2047, 2048, 4095, 4096, 8191, 8200)
    widths = (1, 8, 12, 13, 63, 64, 65, 127, 128, 129)
    slots = (0, 63, 1, 62, 31, 32, 2, 61, 30, 33)
    for n, width, slot in zip(lengths, widths, slots):
        big = tag + report[:n - 2 * len(tag)] + tag[::-1]
        extra = (b"\n", b"\x00", b"R", b"\x81") if n % 2 else ()
        words = list(((tag, tag[::-1]) + extra + probes)[:width])
        for j in range(63, width, 64):
            words[j] = tag
            if j + 1 < width:
                words[j + 1] = tag[::-1]
        yield tiny[:slot] + (big,) + tiny[slot + 1:], tuple(words)

    # Every distinct search is present near the front of the long files.
    # Between them, drop to empty and one-byte rows with scattered duplicates.
    repeated = [b"R", b"\x81", b"\xc3\xa9", b"rack", b"fan", b"rpm", b"\n", tag] * 24
    rng.shuffle(repeated)
    full = tag + b"R\xc3\xa9" + report[:1800]
    files = tiny[:29] + (full, b"", b"R", b"\x81", full) + tiny[34:]
    yield files, tuple(repeated) + (b"\x81",)

    # Split a marker both ways across large and small neighbors. Include
    # empty intervening files and intact copies in separate documents.
    for cut in (1, 2, 5, 9, 10):
        a, b = tag[:cut], tag[cut:]
        files = (
            report[:2200] + a, b, b"", a, b + report[-1664:],
            a, b"", b, tag, b"", report[:192] + tag,
        )
        words = (tag, a, b, tag[1:], tag[:-1], b"\x00", b"\xff", tag) + probes[:57]
        yield files, words

    # A long trailer barely fits, or falls one byte short. Tiny neighbors
    # contain only the endpoints of the trailer.
    trailer = report[:1024 - len(tag)] + tag
    for n in (1023, 1024, 1025, 4095, 8200):
        big = (report + trailer)[-n:]
        files = (trailer[:1], b"", big, trailer[-1:]) + tiny[:60]
        words = (
            trailer, trailer[:-1], trailer[1:], trailer[:-1] + b"!",
            tag, trailer[-1:],
        ) + probes[:59]
        yield files, words

    # Two identical runs surround tiny files. Every short prefix repeats.
    for unit in (b"q", b"\x00\xff", b"ok\n", b"!!!\n"):
        run = (unit * 4096)[:4096]
        words = tuple(unit * i for i in range(1, 33)) + (unit, tag, unit + tag)
        yield (run,) + tiny[1:63] + (run,), words

    # Fill the document byte budget with three large files and 61 scraps.
    gap = 24 * 1024 - 2 * 8200 - sum(map(len, tiny[:61]))
    middle = tag + report[:gap - len(tag)]
    files = (report[:8200],) + tiny[:31] + (middle,) + tiny[31:61] + (report[-8200:],)
    yield files, (tag, b"\x00", b"\x81") + probes[:252] + (tag,)
