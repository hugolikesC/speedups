"""Independent packing checks, including rotation and inclusive mass limits."""

from itertools import permutations

import application


# The checking model tries all rotations and each candidate band directly.
BOXES = (
    ((160, 110, 25), 35),
    ((240, 170, 60), 80),
    ((320, 230, 120), 180),
    ((420, 300, 220), 360),
    ((600, 400, 320), 680),
)
BANDS = (250, 500, 1000, 2000, 3000, 5000, 7500, 10000, 15000, 20000)


def model(item):
    tag = item.split()[-1]
    shape, mass = tag[2:].split("/")
    pad = tag[1] == "P"
    edges = tuple(int(side) + (20 if pad else 0) for side in shape.split("x"))
    for number, (sides, empty) in enumerate(BOXES, 1):
        x, y, z = sides
        if any(a <= x and b <= y and c <= z for a, b, c in permutations(edges)):
            packed = int(mass) + empty + (40 if pad else 0)
            volume = x * y * z
            for band in BANDS:
                if packed <= band and volume <= band * (4000 if tag[0] == "A" else 6000):
                    return f"{tag[:2]}-C{number}-{band}g".encode("ascii")
            break
    return b"MANUAL"


def printable(value, expected):
    assert type(value) is expected and 1 <= len(value) <= 120
    text = value if expected is str else value.decode("ascii")
    assert text.isascii() and text.isprintable()


def compare(items, hand=None, complete=False):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    result = application.fast(items)
    assert type(result) is tuple and result == direct
    if hand is not None:
        assert result == hand
    for value in direct:
        printable(value, bytes)
    assert all(type(value) is bytes for value in result)
    step = 1 if complete else max(1, len(items) // 128)
    for item, value in zip(items[::step], result[::step]):
        assert value == model(item), (item, value)


def hand_checks():
    cases = (
        ("GN160x110x025/00215", b"GN-C1-250g"),
        ("GN025x160x110/00216", b"GN-C1-500g"),
        ("GP140x090x005/00175", b"GP-C1-250g"),
        ("GP140x090x006/00175", b"GP-C2-500g"),
        ("GN240x170x060/00001", b"GN-C2-500g"),
        ("AN240x170x060/00001", b"AN-C2-1000g"),
        ("AN320x230x120/00001", b"AN-C3-3000g"),
        ("GP400x280x200/04600", b"GP-C4-5000g"),
        ("AP400x280x200/04600", b"AP-C4-7500g"),
        ("GN600x400x320/19320", b"GN-C5-20000g"),
        ("GN600x400x320/19321", b"MANUAL"),
        ("AP581x380x300/00010", b"MANUAL"),
    )
    items = tuple(f"PK{i} {spec}" for i, (spec, _) in enumerate(cases))
    assert application.prepare(items[0]) == b"GN160x110x025/00215"
    compare(items, tuple(result for _, result in cases), complete=True)
    compare(items[::-1] + items[::2] * 2, complete=True)


def boundary_checks():
    items = []
    for (x, y, z), tare in BOXES:
        for service in ("GN", "GP", "AN", "AP"):
            delta = 20 if service[1] == "P" else 0
            extra = tare + (40 if delta else 0)
            shape = f"{service}{y-delta:03d}x{z-delta:03d}x{x-delta:03d}"
            for limit in BANDS:
                for grams in (limit - extra - 1, limit - extra, limit - extra + 1):
                    if grams > 0:
                        items.append(f"CASE{len(items)} {shape}/{grams:05d}")
    compare(tuple(items), complete=True)


def generation(seed):
    full = application.make(seed, 8192, 8192)
    catalog = tuple(map(application.prepare, full))
    assert len(set(catalog)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (19, 3), (129, 17),
                 (513, 256), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        tags = tuple(map(application.prepare, items))
        assert len(set(tags)) == k
        for i, (item, tag) in enumerate(zip(items, tags)):
            printable(item, str)
            printable(tag, bytes)
            assert tag == item.split()[-1].encode("ascii") == catalog[i % k]
        compare(items, complete=(n == k))
        compare(items[1::2][::-1] + items[::2])
    return full


def main():
    title = application.label()
    printable(title, str)
    assert len(title) <= 60 and "|" not in title
    hand_checks()
    boundary_checks()
    a, b = generation(1), generation(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    mixed = a[::37] + b[::-53] + a[:9] * 4 + b[-2:] * 11
    compare(mixed, complete=True)
    compare(mixed[::-1])
    compare((a[7],) * 127)
    compare((), ())


if __name__ == "__main__":
    main()
