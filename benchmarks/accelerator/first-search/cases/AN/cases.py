"""Literal searches in multilingual text and fragments of encoded characters."""

from random import Random


def cases(seed):
    rng = Random(seed)
    labels = tuple(
        text.encode("utf-8")
        for text in ("été", "νερό", "قمر", "नदी", "海辺", "바다", "🗺️", "🐈‍⬛")
    )

    # Start and end inside encoded characters, including a variation
    # selector and a zero-width joiner. Keep several overlapping slices.
    for label in labels:
        fragments = tuple(
            label[i:j]
            for i in range(len(label))
            for j in range(i + 1, len(label) + 1)
        )
        files = (label, b"", b"\x00" + label + b"\n", label[::-1], label[1:-1])
        yield files, fragments + (label, label[-1:], b"\x00" + label[:1])

        # Split at every continuation byte, leaving the halves in adjacent files.
        cuts = [i for i, byte in enumerate(label) if byte & 0xC0 == 0x80]
        rng.shuffle(cuts)
        halves = tuple(part for i in cuts for part in (label[:i], label[i:]))
        bridges = tuple(label[i - 1:i + 1] for i in cuts)
        yield halves, (label, label[:-1], label[1:], label) + bridges

    # Similar glyphs with different spellings, case, or normalization.
    forms = tuple(s.encode() for s in ("café", "cafe\u0301", "CAFÉ", "가", "\u1100\u1161"))
    yield forms, forms + (b"e\xcc", b"\xcc\x81", b"\xa9", b"\xea\xb0")
    yield (), forms

    # Invalid encodings, the literal replacement character and separators.
    broken = (b"\x80", b"\xc0\xaf", b"\xed\xa0\x80", b"\xf4\x90\x80\x80", b"\xff")
    symbols = (b"/", b"\n", b"\x00", "\ufffd".encode())
    yield broken + symbols + (b"\x00\n".join(broken),), broken + symbols + (b"\xaf\x00",)

    # A four-byte character can end at a block boundary, straddle it,
    # or start there. The final pair of records splits it across files.
    for edge in (16, 32, 64, 128, 256):
        glyph = rng.choice(("🧵", "🌐", "📚")).encode()
        rows = tuple(b"." * (edge - k) + glyph for k in range(5))
        yield rows + (b"." * (edge - 1) + glyph[:1], glyph[1:]), (
            glyph, glyph[1:-1], b"." + glyph[:2], glyph[-1:], glyph[:3] + b"\x00",
        )

    # Split a longer multilingual stream into 62 records at fixed byte
    # offsets. Reuse the same partial sequence across 64-bit word boundaries.
    for count in (63, 64, 65, 127, 128, 129, 255, 256):
        stream = b"".join(rng.choice(labels) for _ in range(420))[:2046]
        chunks = tuple(stream[i:i + 33] for i in range(0, len(stream), 33))
        words = []
        for j in range(count):
            start = rng.randrange(len(stream) - 32)
            term = stream[start:start + rng.randint(1, 32)]
            if j % 64 in (0, 63) or j == count - 1:
                term = stream[1:8]
            elif j % 4 == 3:
                term = term[:-1] + b"\xff"
            words.append(term)
        yield chunks + (stream[1:], stream[:-1]), tuple(words)

    # Long overlaps in all four byte alignments. Break one character
    # in the middle of a second copy of the repeated text.
    for icon in ("🌊", "🎐"):
        data = icon.encode() * 2050
        changed = data[:4097] + b"\x00" + data[4098:]
        words = tuple(
            data[i:i + size] for i in range(4) for size in (1022, 1023, 1024)
        )
        yield (data, changed, data[:1], data[1:1024]), words + (
            changed[3500:4524], data[-1023:] + b"\xff", data[1:1025],
        )
