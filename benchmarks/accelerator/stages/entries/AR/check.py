"""Independent palette, input contract and ordered batch checks."""

import application


def compare(rows, expected=None):
    plain = tuple(map(application.finish, map(application.prepare, rows)))
    batch = application.fast(rows)
    assert type(batch) is tuple
    assert len(batch) == len(rows)
    for output in (plain, batch):
        assert all(type(index) is int and 0 <= index < 216 for index in output)
    assert batch == plain
    if expected is not None:
        assert plain == expected


def examples():
    # The two sides of each half-step have different nearest levels.
    edits = (
        ("0000 000000", b"000000", 0),
        ("FFFF FFFFFF", b"FFFFFF", 215),
        ("0004 FF0000", b"FF0000", 180),
        ("0004 00FF00", b"00FF00", 30),
        ("F120 0000FF", b"0000FF", 5),
        ("11FF 197FE5", b"197FE5", 16),
        ("2C7A 1A80E6", b"1A80E6", 59),
        ("7BF0 3399FF", b"3399FF", 59),
        ("0001 000000", b"000000", 0),
    )
    for row, key, index in edits:
        token = application.prepare(row)
        assert type(token) is bytes and token == key
        assert application.finish(token) == index
        compare((row,), (index,))
    compare(tuple(row for row, _, _ in edits), tuple(index for _, _, index in edits))
    compare((), ())
    compare(("FA50 000000",) * 513, (0,) * 513)
    compare(("0000 FFFFFF", "FFFF 000000") * 1024, (215, 0) * 1024)


def palette():
    # Enumerate the entire palette in index order.
    swatches = tuple(
        f"01AB {r:02X}{g:02X}{b:02X}"
        for r in range(0, 256, 51)
        for g in range(0, 256, 51)
        for b in range(0, 256, 51)
    )
    compare(swatches, tuple(range(216)))

    # Check every possible byte against a nearest-neighbor search.
    steps = (0, 51, 102, 153, 204, 255)
    nearest = tuple(min(range(6), key=lambda i: abs(steps[i] - c)) for c in range(256))
    for shift, weight in ((16, 36), (8, 6), (0, 1)):
        rows = tuple(f"FFFF {c << shift:06X}" for c in range(256))
        compare(rows, tuple(index * weight for index in nearest))


def nearest_swatches(rows):
    # Search whole RGB triples without the channel rounding formula.
    cube = tuple((r, g, b) for r in range(0, 256, 51)
                 for g in range(0, 256, 51) for b in range(0, 256, 51))
    expected = []
    for row in rows:
        r, g, b = (int(row[i:i + 2], 16) for i in (5, 7, 9))
        distances = [(r - x) ** 2 + (g - y) ** 2 + (b - z) ** 2 for x, y, z in cube]
        expected.append(distances.index(min(distances)))
    compare(rows, tuple(expected))


def generated(seed):
    full = application.make(seed, 8192, 8192)
    keys = tuple(map(application.prepare, full))
    assert len(set(keys)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (17, 17), (129, 17), (257, 128),
                 (8192, 127), (8192, 8191), (8192, 8192)):
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == n
        assert rows == application.make(seed, n, k)
        assert len(set(rows)) == len({row[:4] for row in rows}) == n
        tokens = tuple(map(application.prepare, rows))
        assert len(set(tokens)) == k
        for i, (row, token) in enumerate(zip(rows, tokens)):
            assert type(row) is str and len(row) == 11 and row[4] == " "
            assert all(c in "0123456789ABCDEF" for c in row[:4] + row[5:])
            assert type(token) is bytes and token == row[5:].encode("ascii")
            assert token == keys[i % k]
        compare(rows)
        compare(rows[1::2] + rows[::2][::-1])
    return full


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60 and "|" not in name
    assert name.isascii() and name.isprintable()
    examples()
    palette()
    first = generated(1)
    second = generated(2)
    assert first != second
    assert application.prepare(first[0]) != application.prepare(second[0])
    nearest_swatches(first[::127] + second[::-129] + ("abcd aBcD12",))
    compare(first[::3] + second[::-3] + first[:17] * 5)
    compare((first[4], second[3], first[4], second[5]) * 57)
    print("All palette and batch checks passed")


if __name__ == "__main__":
    main()
