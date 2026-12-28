"""Check tab measurements using glyph counts relative to the standard width."""

import application


def reference(text):
    glyphs = text.decode("ascii").upper()
    total = 12 + len(glyphs) - 1 + 7 * len(glyphs)
    total -= 4 * sum(glyphs.count(c) for c in " I1.!:")
    total -= 3 * sum(glyphs.count(c) for c in "-/()[]")
    total += 3 * sum(glyphs.count(c) for c in "MW@")
    return total + (-total % 4)


def compare(items):
    expected = tuple(map(reference, items))
    individual = tuple(map(application.convert, items))
    batch = application.fast(items)
    assert type(batch) is tuple
    assert all(type(x) is int and abs(x) < 2**62 for x in individual)
    assert all(type(x) is int for x in batch)
    assert individual == expected == batch


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    # wi-1 uses 10 + 3 + 4 + 3 pixels, three gaps and twelve margin pixels.
    examples = ((b"wi-1", 36), (b"I", 16), (b"/", 16), (b"MW", 36),
                (b"Main 1", 52), (b"abc", 36), (b"W.I", 32))
    for text, width in examples:
        assert application.convert(text) == width
        assert application.fast((text,)) == (width,)
    compare(tuple(text for text, _ in examples))
    compare(())
    compare(tuple(bytes([c]) for c in range(32, 127)) + (b"W" * 96,))
    batches = []
    for seed in (1, 2):
        full = application.unique(seed, 8192)
        for n in (0, 1, 2, 17, 211, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == full[:n] == application.unique(seed, n)
            assert all(type(x) is bytes and 1 <= len(x) <= 96
                       and all(32 <= byte <= 126 for byte in x) for x in items)
            compare(items)
        compare(full[1::2] + full[::2])
        compare(full[:7][::-1] * 91)
        compare((full[-1],) * 128)
        batches.append(full)
    first, second = batches
    assert first != second and first[0] != second[0]
    mixed = second[13:55] + first[7:35] + second[:35] + first[3:10]
    compare(mixed)
    compare(mixed[::-1])
    print("Passed hand examples, ASCII coverage, both 8192-label sets and mixed batches.")


if __name__ == "__main__":
    main()
