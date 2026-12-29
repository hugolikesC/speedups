"""Check both conversions against the palette itself and check the input model."""

from itertools import product

import application


def compare(items, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(index) is int and 16 <= index <= 255 for index in direct)
    assert all(type(index) is int for index in actual)
    assert actual == direct
    if expected is not None:
        assert actual == expected


def examples():
    # Exact palette hits, a cube versus gray tie, and two midpoint ties.
    colors = (0x000000, 0x040404, 0x050505, 0x0D0D0D, 0x0E0E0E,
              0x730000, 0x740000, 0x5F87AF, 0x808080, 0xFF0000,
              0x00FF00, 0x0000FF, 0xEEEEEE, 0xFFFFFF,
              0x000408, 0x010408, 0x739BC3, 0x749CC4)
    expected = (16, 16, 232, 232, 233, 52, 88, 67, 244, 196, 46, 21, 255, 231,
                16, 232, 67, 110)
    records = tuple(((i + 25) << 24) | rgb for i, rgb in enumerate(colors))
    assert tuple(map(application.prepare, records)) == colors
    compare(records, expected)
    compare((records[7],) * 73, (67,) * 73)
    compare((), ())


def nearest(rgb, palette):
    # Independent full search, in order so the first tied index wins.
    r, g, b = rgb // 65536, rgb // 256 % 256, rgb % 256
    best = 3 * 255 * 255 + 1
    for index, (x, y, z) in enumerate(palette, 16):
        distance = (r - x) ** 2 + (g - y) ** 2 + (b - z) ** 2
        if distance < best:
            best = distance
            winner = index
    return winner


def check_cost_rows():
    # Independently unpack every row entry and compare with explicit squared
    # distances. For a fixed level only the channel sum affects the difference
    # from black, even for the gray row with three unequal channels.
    cube = (0, 95, 135, 175, 215, 255)
    for levels, width, base, stride in ((cube, 1, 16, 36), (cube, 1, 0, 6),
                                        (cube, 1, 0, 1), (range(8, 239, 10), 3, 232, 1)):
        row = application._costs(levels, width, base, stride)
        assert len(row) == 255 * width + 1
        for total, packed in enumerate(row):
            values = tuple((total + i) // width for i in range(width))
            distance, index = min((sum((c - v) ** 2 for c in values), base + j * stride)
                                  for j, v in enumerate(levels))
            black = sum(c * c for c in values)
            assert divmod(packed, 256) == (distance - black, index)


def check_palette():
    levels = (0, 95, 135, 175, 215, 255)
    palette = tuple(product(levels, repeat=3)) + tuple((v, v, v) for v in range(8, 239, 10))
    entries = tuple((r << 16) | (g << 8) | b for r, g, b in palette)
    compare(entries, tuple(range(16, 256)))

    # Exercise every possible single channel and every possible channel sum
    # after a prefix of unrelated colors, including both sides of each tie.
    prefix = tuple((v << 16) | 0x804D for v in range(256))
    axes = tuple(v << shift for shift in (0, 8, 16) for v in range(256))
    sums = tuple((s // 3 << 16) | ((s + 1) // 3 << 8) | ((s + 2) // 3)
                 for s in range(766))
    edges = (47, 48, 115, 116, 155, 156, 195, 196, 235, 236)
    corners = tuple((r << 16) | (g << 8) | b for r, g, b in product(edges, repeat=3))
    colors = prefix + axes + sums + entries + corners
    expected = tuple(nearest(rgb, palette) for rgb in colors)
    compare(colors, expected)
    compare(colors[::-1], expected[::-1])


def check_generation():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    sizes = ((0, 0), (1, 1), (32, 1), (129, 17), (192, 64),
             (193, 65), (255, 254), (8192, 127), (8192, 8192))
    for seed in (1, 2):
        pool = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
        for n, k in sizes:
            items = application.make(seed, n, k)
            assert type(items) is tuple and len(items) == n
            assert items == application.make(seed, n, k)
            assert all(type(row) is int and 0 <= row <= 10**15 for row in items)
            assert len(set(items)) == len({row >> 24 for row in items}) == n
            values = tuple(map(application.prepare, items))
            assert all(type(v) is int and 0 <= v <= 0xFFFFFF for v in values)
            assert len(set(values)) == k
            assert values == tuple(pool[i % k] for i in range(n))
            compare(items)
            compare(items[1::2] + items[::2][::-1])

    a = application.make(1, 317, 99)
    b = application.make(2, 317, 99)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    compare(a + b[::-1] + a[::3] + b + (a[0], 10**15, 0))


if __name__ == "__main__":
    examples()
    check_cost_rows()
    check_palette()
    check_generation()
