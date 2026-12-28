"""Check the catalogue and names independently of the numeric formatter."""

import application


def spelling(item):
    digits = str(item).zfill(12)
    parts = (digits[:-9], digits[-9:-6], digits[-6:-3], digits[-3:])
    return "_".join(parts) + ".tif"


def check(items):
    expected = tuple(spelling(item) for item in items)
    simple = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple
    assert actual == simple == expected
    for output in (simple, actual):
        assert all(type(s) is str and 0 < len(s) <= 128 for s in output)


def catalogue(seed):
    large = application.unique(seed, 8192)
    for n in (0, 1, 3, 15, 16, 17, 256, 513, 8192):
        values = application.unique(seed, n)
        assert type(values) is tuple and len(values) == len(set(values)) == n
        assert values == application.unique(seed, n) == large[:n]
        for item in values:
            assert type(item) is int and 0 <= item <= 10**12
            parts = spelling(item)[:-4].split("_")
            assert len(parts) == 4 and all(len(p) == 3 for p in parts)
            assert all(1 <= int(s) <= bound
                       for s, bound in zip(parts, (900, 100, 52, 256)))
        check(values)
    return large


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    hand = (
        (0, "000_000_000_000.tif"),
        (4_007_009_002, "004_007_009_002.tif"),
        (12_034_056_078, "012_034_056_078.tif"),
        (900_100_052_256, "900_100_052_256.tif"),
        (999_999_999_999, "999_999_999_999.tif"),
        (1_000_000_000_000, "1000_000_000_000.tif"),
    )
    for key, name in hand:
        assert application.convert(key) == name
        assert application.fast((key,)) == (name,)
    check(tuple(key for key, _ in hand) * 8)

    first, second = catalogue(1), catalogue(2)
    assert first[0] != second[0]
    check(first[1::2] + first[::2])
    check(second[::-1])
    check((first[10],) * 8192)
    check((second[0], first[1], second[0], first[0]) * 64)
    check(first[:12] + first[:4])
    check(first[:13] + first[:3])
    mixed = second[:256] + first[:256]
    check(mixed * 8 + mixed[::-1])
    check(first[:32] + (10**12,))
    check(())


if __name__ == "__main__":
    main()
