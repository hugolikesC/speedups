"""Check drawing geometry independently of the two label implementations."""

import application


def text(value):
    assert type(value) is str and 1 <= len(value) <= 120
    assert value.isascii() and value.isprintable()


def compare(items, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == direct
    if expected is not None:
        assert direct == expected
    for left, right in zip(actual, direct):
        text(left)
        text(right)


def examples():
    cases = (
        (0, "0000000000000000", "Column A (x 0-255), row 1 (y 0-255)"),
        (0xFFFF, "0000000000000000", "Column A (x 0-255), row 1 (y 0-255)"),
        (0x10000, "0000000000000001", "Column A (x 0-255), row 2 (y 256-511)"),
        (0x20000, "0000000000000010", "Column B (x 256-511), row 1 (y 0-255)"),
        (0x02820000, "0000001010000010", "Column Z (x 6400-6655), row 1 (y 0-255)"),
        (0x028C1234, "0000001010001100", "Column AA (x 6656-6911), row 3 (y 512-767)"),
        (0xFFFFFFFF, "1111111111111111", "Column IV (x 65280-65535), row 256 (y 65280-65535)"),
    )
    for point, path, label in cases:
        assert application.prepare(point) == path
        assert application.finish(path) == label
    compare(tuple(case[0] for case in cases), tuple(case[2] for case in cases))


def all_sections():
    # Build the index from known grid coordinates, one pair of bits at a time.
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    names = tuple(a + b for a in ("", *letters) for b in letters)
    for y in range(256):
        points = []
        expected = []
        for x in range(256):
            section = 0
            for bit in range(7, -1, -1):
                section = 4 * section + 2 * ((x >> bit) & 1) + ((y >> bit) & 1)
            points.append((section << 16) + 256 * y + x)
            expected.append(f"Column {names[x]} (x {256*x}-{256*(x+1)-1}), "
                            f"row {y+1} (y {256*y}-{256*(y+1)-1})")
        compare(tuple(points), tuple(expected))


def generated():
    sizes = ((0, 0), (1, 1), (32, 1), (129, 17), (383, 256),
             (8192, 1), (8192, 127), (8192, 8191), (8192, 8192))
    for seed in (1, 2):
        full = application.make(seed, 8192, 8192)
        reference = tuple(map(application.prepare, full))
        for n, k in sizes:
            points = application.make(seed, n, k)
            assert points == application.make(seed, n, k)
            assert type(points) is tuple and len(points) == len(set(points)) == n
            assert all(type(point) is int and 0 <= point < 2**32 for point in points)
            paths = tuple(map(application.prepare, points))
            assert len(set(paths)) == k
            for i, path in enumerate(paths):
                text(path)
                assert len(path) == 16 and path == reference[i % k]
            compare(points)
            compare(points[2::3] + points[::3] + points[1::3])
    left = application.make(1, 129, 17)
    right = application.make(2, 129, 17)
    assert left != right
    mixed = tuple(x for pair in zip(left, right[::-1]) for x in pair)
    compare(mixed + left + mixed[::-1] + right[:1] * 20)


if __name__ == "__main__":
    title = application.label()
    text(title)
    assert len(title) <= 60 and "|" not in title
    examples()
    all_sections()
    generated()
    print("Drawing section checks passed")
