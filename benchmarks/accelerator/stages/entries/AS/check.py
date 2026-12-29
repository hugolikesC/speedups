"""Compare the two paths with an exhaustive nearest-swatch search."""

import application


# Explicit palette coordinates, with the tie-winning row first.
_PALETTE = (
    (0, 0, 0, b"Black"), (0, 0, 255, b"Blue"),
    (0, 255, 0, b"Green"), (0, 255, 255, b"Cyan"),
    (255, 0, 0, b"Red"), (255, 0, 255, b"Magenta"),
    (255, 255, 0, b"Yellow"), (255, 255, 255, b"White"),
    (64, 64, 64, b"Charcoal"), (64, 64, 191, b"Muted blue"),
    (64, 191, 64, b"Muted green"), (64, 191, 191, b"Muted cyan"),
    (191, 64, 64, b"Muted red"), (191, 64, 191, b"Muted magenta"),
    (191, 191, 64, b"Muted yellow"), (191, 191, 191, b"Silver"),
)


def _reference(item):
    _, fill, paper = item.split()
    alpha = int(fill[-2:], 16)
    channels = []
    for start in (1, 3, 5):
        front = int(fill[start:start + 2], 16)
        back = int(paper[start:start + 2], 16)
        channels.append(back + round((front - back) * alpha / 255))
    r, g, b = channels
    name = min(_PALETTE, key=lambda p: (r - p[0]) ** 2 + (g - p[1]) ** 2
               + (b - p[2]) ** 2)[3]
    return b"#" + bytes(channels).hex().upper().encode("ascii") + b" " + name


def _printable(value):
    return type(value) is bytes and 1 <= len(value) <= 120 and all(
        32 <= c <= 126 for c in value)


def _batch(rows):
    expected = tuple(map(application.finish, map(application.prepare, rows)))
    actual = application.fast(rows)
    assert type(actual) is tuple and actual == expected
    assert all(type(value) is bytes for value in expected)
    assert all(_printable(value) for value in actual)
    return expected


def _examples():
    examples = (
        (b"path-0001 #FF0000FF #20242C", b"#FF0000 Red"),
        (b"path-0002 #FF000080 #FFFFFF", b"#FF7F7F Muted red"),
        (b"path-0003 #FF00007F #FFFFFF", b"#FF8080 Silver"),
        (b"path-0004 #FFEEDD00 #404040", b"#404040 Charcoal"),
        (b"path-0005 #202020FF #FFFFFF", b"#202020 Black"),
        (b"path-0006 #202021FF #FFFFFF", b"#202021 Charcoal"),
        (b"path-0007 #80808080 #000000", b"#404040 Charcoal"),
        (b"path-0008 #80808080 #FFFFFF", b"#BFBFBF Silver"),
    )
    assert application.prepare(examples[1][0]) == b"#FF000080 #FFFFFF"
    rows, answers = zip(*examples)
    assert _batch(rows) == answers == tuple(map(_reference, rows))

    # Both sides of the row boundary in each of the eight RGB corners.
    cases = []
    for corner in range(8):
        for total in (95, 96, 97):
            for distances in ((0, 0, total), (32, total - 64, 32)):
                rgb = tuple(255 - d if corner & bit else d
                            for d, bit in zip(distances, (4, 2, 1)))
                cases.append(b"sample #%02X%02X%02XFF #000000" % rgb)
    cases.extend(b"sample #EA087F%02X #11FF80" % a for a in range(256))
    assert _batch(tuple(cases)) == tuple(map(_reference, cases))


def _generated(seed):
    catalogue = application.make(seed, 8192, 8192)
    prepared = tuple(map(application.prepare, catalogue))
    assert _batch(catalogue) == tuple(map(_reference, catalogue))
    for n, k in ((0, 0), (1, 1), (32, 1), (31, 7), (129, 17),
                 (257, 256), (8192, 127), (8192, 8192)):
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == application.make(seed, n, k)
        assert all(_printable(row) for row in rows)
        keys = tuple(map(application.prepare, rows))
        assert len(set(keys)) == k and all(_printable(key) for key in keys)
        assert all(key == prepared[i % k] for i, key in enumerate(keys))
        _batch(rows)
        _batch(rows[1::2] + rows[::2])
    return catalogue


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    _examples()
    first, second = _generated(1), _generated(2)
    assert first != second
    mixed = first[::5] + second[::-7] + first[::5] + first[1:2] * 64
    assert _batch(mixed[::-1]) == _batch(mixed)[::-1]
    _batch(())
    print("Palette, blending, residue and batch checks passed.")


if __name__ == "__main__":
    main()
