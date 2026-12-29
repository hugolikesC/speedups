"""Verify the point generator, tile boundaries and complete ordered replies."""

import application


def _ascii(value):
    assert type(value) is bytes and 1 <= len(value) <= 120
    assert all(32 <= c <= 126 for c in value)


def _expected(point):
    cell, offsets = point.split(b"/")
    x, y = cell.split(b",")
    dx, dy = offsets.split(b",")
    assert len(x) == len(y) == 2 and len(dx) == len(dy) == 3
    assert all(part.isdigit() for part in (x, y, dx, dy))
    # Independent one-based spreadsheet conversion, with no column limit.
    number = int(x) + 1
    name = ""
    while number:
        number, letter = divmod(number - 1, 26)
        name = chr(ord("A") + letter) + name
    return (name + str(100 - int(y))).encode("ascii")


def _check(points):
    keys = tuple(map(application.prepare, points))
    direct = tuple(map(application.finish, keys))
    actual = application.fast(points)
    assert type(actual) is tuple
    assert actual == direct == tuple(map(_expected, points))
    for point, key, value, result in zip(points, keys, direct, actual):
        _ascii(point)
        _ascii(key)
        _ascii(value)
        _ascii(result)
        assert key == point.split(b"/")[0]
    return keys


def _hand():
    pairs = (
        (b"00,00/000,000", b"A100"),
        (b"00,99/999,000", b"A1"),
        (b"25,50/027,081", b"Z50"),
        (b"26,99/002,005", b"AA1"),
        (b"27,63/042,960", b"AB37"),
        (b"51,01/111,333", b"AZ99"),
        (b"52,70/001,999", b"BA30"),
        (b"77,96/382,420", b"BZ4"),
        (b"78,99/075,621", b"CA1"),
        (b"99,00/999,999", b"CV100"),
        (b"27,63/999,999", b"AB37"),
    )
    points, expected = zip(*pairs)
    assert application.prepare(b"27,63/042,960") == b"27,63"
    assert application.fast(points) == expected
    _check(points)
    _check(points[::-1] + points + points[:1] * 7)
    _check(())


def _generated(seed):
    reference = application.make(seed, 8192, 8192)
    keys = tuple(map(application.prepare, reference))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                 (8192, 1), (8192, 127), (8192, 8192)):
        points = application.make(seed, n, k)
        assert type(points) is tuple and len(points) == len(set(points)) == n
        assert points == application.make(seed, n, k)
        prepared = _check(points)
        assert len(set(prepared)) == k
        assert all(value == keys[i % k] for i, value in enumerate(prepared))
    return reference


if __name__ == "__main__":
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    _hand()
    first, second = _generated(1), _generated(2)
    assert first != second
    _check(first[1::2] + first[::2])
    _check(first[75::-3] + second[41:206] * 2 + first[:41] + second[::43])
    _check(tuple(b"%02d,%02d/500,500" % (x, y)
                 for x in range(100) for y in range(100)))
