"""Deterministic checks of the catalog format, placement and batch paths."""

import application


def pack(width, height, turns, slot):
    return ((width * 65536 + height) * 4 + turns) * 16384 + slot


def reference(item):
    shape, turns = divmod(item // 16384, 4)
    w, h = divmod(shape, 65536)
    if turns in (1, 3):
        w, h = h, w
    assert 1 <= w <= 65535 and 1 <= h <= 65535
    # Multiply the three possible scale limits by the common denominator w*h.
    scaled = min(w * h, 320 * h, 180 * w)
    fw, fh = max(1, scaled // h), max(1, scaled // w)
    return "%dx%d" % (w, h), "%dx%d+%d+%d" % (
        fw, fh, (320 - fw) // 2, (180 - fh) // 2)


def text(value):
    assert type(value) is str and 1 <= len(value) <= 120
    assert value.isascii() and value.isprintable()


def compare(items):
    assert type(items) is tuple
    assert all(type(item) is int and 0 <= item <= 10**15 for item in items)
    prepared = tuple(map(application.prepare, items))
    expected = tuple(map(application.finish, prepared))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    for item, size, geometry, output in zip(items, prepared, expected, actual):
        text(size)
        text(geometry)
        text(output)
        assert (size, geometry) == reference(item)
    return prepared


def hand():
    cases = (
        (1920, 1080, 0, "1920x1080", "320x180+0+0"),
        (1920, 1080, 1, "1080x1920", "101x180+109+0"),
        (1024, 768, 2, "1024x768", "240x180+40+0"),
        (1080, 1920, 3, "1920x1080", "320x180+0+0"),
        (800, 800, 1, "800x800", "180x180+70+0"),
        (160, 90, 0, "160x90", "160x90+80+45"),
        (641, 320, 0, "641x320", "320x159+0+10"),
        (65535, 1, 2, "65535x1", "320x1+0+89"),
        (1, 65535, 0, "1x65535", "1x180+159+0"),
    )
    items = []
    for i, (w, h, turns, size, geometry) in enumerate(cases):
        item = pack(w, h, turns, 16383 - i)
        assert application.prepare(item) == size
        assert application.finish(size) == geometry
        assert application.fast((item,)) == (geometry,)
        items.append(item)
    compare(tuple(items) * 3)


def boundaries():
    dims = (1, 2, 179, 180, 181, 319, 320, 321, 65535)
    compare(tuple(pack(w, h, turns, 0) for w in dims for h in dims for turns in range(4)))
    widths = tuple(pack(w * 2, 360, 0, w) for w in range(1, 321))
    heights = tuple(pack(640, h * 2, 0, h) for h in range(1, 181))
    compare(widths + heights + heights[::-1] + widths[::-1])


def generated(seed):
    full = application.make(seed, 8192, 8192)
    pool = tuple(map(application.prepare, full))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                 (8192, 127), (8192, 8191), (8192, 8192)):
        items = application.make(seed, n, k)
        assert items == application.make(seed, n, k)
        assert len(items) == len(set(items)) == n
        assert len({word % 16384 for word in items}) == n
        prepared = compare(items)
        assert len(set(prepared)) == k
        assert prepared == tuple(pool[i % k] for i in range(n))
    return full


def main():
    name = application.label()
    text(name)
    assert len(name) <= 60 and "|" not in name
    hand()
    boundaries()
    first, second = generated(1), generated(2)
    assert first != second
    compare(first[::-1])
    compare(first[1::2] + first[::2])
    mixed = first[::3] + second[1::3]
    compare(mixed)
    compare(mixed[:19] * 10 + mixed[-40:][::-1])
    recurring = application.make(1, 8192, 127)
    compare(recurring[::2] + recurring[1::2][::-1])
    compare(())
    print("PASS hand cases, boundaries, residues, permutations and mixed seeds")


if __name__ == "__main__":
    main()
