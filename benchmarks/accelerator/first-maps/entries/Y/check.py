"""Check the generator, timetable arithmetic and ordered batch replies."""

import application


def compare(items):
    expected = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple and result == expected
    for scalar, batched in zip(expected, result):
        assert type(scalar) is type(batched) is int
        assert 0 <= batched < 2**62


def hand():
    # At station 2 the first outward arrival is 18000 + 110 + 25 + 85.
    # The full line needs 3455 running seconds and 30 stops of 25 seconds.
    examples = (
        (0, 18000), (1, 18110), (2, 18220), (31, 22205),
        (63, 18180), (62, 18275), (61, 18445), (32, 22385),
        (11 * 64, 24600), (12 * 64, 25200),
        (47 * 64, 35700), (48 * 64, 36000),
        (83 * 64, 57000), (84 * 64, 57600),
        (119 * 64, 68100), (120 * 64, 68400),
        (137 * 64, 78600), (138 * 64, 79200),
        (145 * 64, 85500), (145 * 64 + 31, 89705), (145 * 64 + 32, 89885),
    )
    items = tuple(item for item, answer in examples)
    expected = tuple(answer for item, answer in examples)
    assert tuple(map(application.convert, items)) == expected
    assert application.fast(items) == expected
    compare(items)


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    hand()
    samples = []
    for seed in (1, 2):
        for n in (0, 1, 7, 11, 12, 13, 127, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and items == application.unique(seed, n)
            assert len(items) == len(set(items)) == n
            assert all(type(x) is int and 0 <= x < 146 * 64 <= 10**12 for x in items)
            compare(items)
            compare(items[::-1])
        samples.append(items)
    a, b = samples
    assert a != b
    compare(a[1::2] + a[::2])
    compare((b[9],) * 513)
    compare((a[0], b[7], a[2], a[0]) * 37)
    compare(a[:4096] + b[-4096:])
    compare(a[::9] + b[::7] + a[::9])
    compare(tuple(range(146 * 64)))


if __name__ == "__main__":
    main()
