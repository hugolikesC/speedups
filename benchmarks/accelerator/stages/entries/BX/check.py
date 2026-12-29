"""Exact checks for the artwork tile catalogue and display labels."""

import application


def text(value, limit=120):
    assert type(value) is str and 1 <= len(value) <= limit
    assert value.isascii() and value.isprintable()


def compare(items):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert actual == direct
    for expected, received in zip(direct, actual):
        text(expected)
        text(received)
    return actual


def examples():
    cases = (
        (0, "0000", "Tile 0000  A1  X 0-127  Y 0-127"),
        (16383, "0000", "Tile 0000  A1  X 0-127  Y 0-127"),
        (16384, "0001", "Tile 0001  B1  X 128-255  Y 0-127"),
        (409600, "0019", "Tile 0019  Z1  X 3,200-3,327  Y 0-127"),
        (4_620_305, "011A", "Tile 011A  AA2  X 3,328-3,455  Y 128-255"),
        (4_194_303, "00FF", "Tile 00FF  IV1  X 32,640-32,767  Y 0-127"),
        (4_194_304, "0100", "Tile 0100  A2  X 0-127  Y 128-255"),
        (1_073_741_823, "FFFF", "Tile FFFF  IV256  X 32,640-32,767  Y 32,640-32,767"),
    )
    for pixel, code, answer in cases:
        assert application.prepare(pixel) == code
        assert application.finish(code) == answer
    assert compare(tuple(case[0] for case in cases)) == tuple(case[2] for case in cases)


def verify_pool(seed):
    reference = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
    sizes = ((0, 0), (1, 1), (32, 1), (31, 7), (129, 17), (257, 256),
             (513, 129), (8192, 1), (8192, 127), (8192, 8192))
    for n, k in sizes:
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert all(type(v) is int and 0 <= v < 2**30 for v in items)
        assert items == application.make(seed, n, k)
        codes = tuple(map(application.prepare, items))
        assert len(set(codes)) == k
        for i, code in enumerate(codes):
            text(code)
            assert code == reference[i % k]
        compare(items)
        compare(items[1::2] + items[::2])
    return application.make(seed, 257, 41)


def all_tiles():
    # Independent one-based spreadsheet conversion and byte spelling.
    names = []
    for number in range(1, 257):
        name = ""
        while number:
            number, digit = divmod(number - 1, 26)
            name = chr(65 + digit) + name
        names.append(name)
    for start in range(0, 65536, 8192):
        tiles = range(start, start + 8192)
        pixels = tuple(tile * 16384 + tile % 16384 for tile in tiles)
        replies = compare(pixels)
        for tile, pixel, reply in zip(tiles, pixels, replies):
            code = tile.to_bytes(2, "big").hex().upper()
            assert application.prepare(pixel) == code
            row, col = divmod(tile, 256)
            left, top = 128 * col, 128 * row
            expected = "Tile {}  {}{}  X {:,}-{:,}  Y {:,}-{:,}".format(
                code, names[col], row + 1, left, left + 127, top, top + 127)
            assert reply == expected


def main():
    label = application.label()
    text(label, 60)
    assert "|" not in label
    examples()
    first = verify_pool(1)
    second = verify_pool(2)
    assert first != second
    mixed = tuple(v for pair in zip(first, reversed(second)) for v in pair)
    compare(mixed + mixed[::-1] + mixed[:17])
    compare((first[0],) * 129)
    compare(())
    all_tiles()


if __name__ == "__main__":
    main()
