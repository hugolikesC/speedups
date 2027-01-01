"""Literal searches across line breaks, whitespace and control bytes."""

from random import Random


def cases(seed):
    rng = Random(seed)
    tag = bytes(rng.randrange(65, 91) for _ in range(4))
    controls = bytes((0, 8, 9, 10, 11, 12, 13, 26, 27, 28, 29, 30, 31, 32, 127, 133))
    singles = tuple(bytes((c,)) for c in controls)

    # Empty files, split CRLF, tabs and significant trailing spaces.
    yield (), (b"\r\n",)
    yield (b"",) * 64, singles
    yield (tag + b"\r", b"", b"\n" + tag, b"\r", b"\n"), (
        b"\r\n", tag + b"\r\n", b"\r\n" + tag, b"\n\r", b"\r", b"\n",
    )
    gaps = (b" ", b"  ", b"\t", b"\t ", b" \t", b"\v", b"\f", b"\xa0", b"\xc2\xa0")
    yield tuple(tag + gap for gap in gaps), gaps + tuple(tag + gap for gap in gaps)

    # All byte pairs from the control alphabet, then duplicate CRLF
    # terms immediately before and after output-word boundaries.
    pairs = [a + b for a in singles for b in singles]
    rng.shuffle(pairs)
    records = (b"\r\n", b"\n\r", b"\r\r", b"\x00\r\n\x00", b"") + tuple(
        bytes(rng.choice(controls) for _ in range(size)) for size in range(1, 60)
    )
    yield records, tuple(pairs)
    for count in (63, 64, 65, 127, 128, 129, 193, 256):
        queries = pairs[:count]
        for index in (0, 63, 64, 127, 128, 191, 192, 255):
            if index < count:
                queries[index] = b"\r\n"
        yield records, tuple(queries)

    # Insert one control byte between CR and LF, including NUL and SUB.
    split = tuple(b"\r" + bytes((c,)) + b"\n" for c in (*range(32), *range(128, 160)))
    yield tuple(tag + gap + tag for gap in split), split + (b"\r\n", b"\x1a", b"\x00")

    # A progress display can overwrite text using CR or backspace.
    yield (tag + b" 90%\r" + tag + b" 99%\r\n", b"99\b8%", b"98%", b"\x1a\n"), (
        b"90%\r" + tag, b"%\r\n", b"99%", b"99\b8%", b"98%", b"\b", b"\x1a\n",
    )

    # Raw and UTF-8 line separators, including isolated fragments.
    breaks = (b"\n", b"\r", b"\r\n", b"\n\r", b"\x85", b"\xc2\x85",
              b"\xe2\x80\xa8", b"\xe2\x80\xa9")
    lines = tuple(tag + sep + b"end" for sep in breaks)
    for sep in breaks:
        fragments = (
            tag + sep + b"end", tag + sep[:1], sep[1:] + b"end",
            b"\xff" + sep + b"\x00", sep * 3,
        )
        yield fragments, breaks + lines + (b"\x80", b"\xc2", sep * 2, b"\xff" + sep, sep + b"\x00")

    # Put CR and LF on opposite sides of a power-of-two byte offset.
    # Also expose the very same halves as separate documents.
    for edge in (8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192):
        left = b" " * (edge - 3) + b"\x00\xff\r"
        right = b"\n\t" + tag + b"\x1f\r"
        joined = left + right
        yield (joined, left, b"", right), singles + (
            b"\r\n", b"\r\n\t", b"\x00\xff\r\n", left[-1024:], joined[-1024:],
            right, b"\n\t" + tag, b"\r\n" + tag, b"\x1f\r\n",
        )

    # Overlapping runs and nearly identical 1024-byte words.
    widths = (1, 2, 3, 7, 8, 15, 16, 31, 32, 63, 64, 65, 127, 128, 255, 256,
              511, 512, 1022, 1023, 1024)
    for unit in (b"\r\n", b"\t", b"\x1b\f", b"\x00", b"\x1e\x1f\v"):
        run = (unit * (4096 // len(unit) + 1))[:4096]
        terms = tuple(run[:width] for width in widths)
        yield (run, run[:1023], run[1:1025], tag + run[:1024]), terms + (
            run[:1024], run[1:1025], run[:1023] + b"\xff", tag + run[:1020],
        )
