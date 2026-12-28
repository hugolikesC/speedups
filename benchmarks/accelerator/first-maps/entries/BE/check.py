"""Check byte order, exact values, input generation and repeated styles."""

import application


def _check(items):
    expected = tuple(((a * 256 + b) * 256 + c) * 256 + d for a, b, c, d in items)
    single = tuple(map(application.convert, items))
    batch = application.fast(items)
    assert type(batch) is tuple and batch == single == expected
    for values in (single, batch):
        assert all(type(x) is int and 0 <= x < 2**32 for x in values)


def _catalogue(seed):
    full = application.unique(seed, 8192)
    for n in (0, 1, 2, 3, 4, 27, 513, 8192):
        tags = application.unique(seed, n)
        assert type(tags) is tuple and tags == full[:n]
        assert len(tags) == len(set(tags)) == n
        assert all(type(tag) is bytes and len(tag) == 4 and
                   all(32 <= v <= 126 for v in tag) for tag in tags)
        _check(tags)
    return full


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert "|" not in name and all(32 <= ord(c) <= 126 for c in name)

    tags = (b"ABCD", b"TEXT", b"IMG ", b"T02A", b"    ", b"~~~~", b"ABCD")
    expected = (1094861636, 0x54455854, 0x494D4720, 0x54303241,
                0x20202020, 0x7E7E7E7E, 1094861636)
    assert tuple(map(application.convert, tags)) == expected
    assert application.fast(tags) == expected
    _check(tags)
    _check(())
    _check((b"GRID",) * 4)
    _check((b"TEXT",) * 8192)

    left = _catalogue(1)
    right = _catalogue(2)
    assert left != right
    _check(left[::-1])
    _check(right[1::2] + right[::2])
    mixed = left[20:35] + right[-12:] + left[20:35]
    _check(mixed * 13)
    _check((right[0],) * 80 + (left[0],) + (right[0],) * 80)
    _check(left[::3] + right[1::3] + left[2::3])
    print("PASS both catalogues, hand values, permutations, duplicates and mixed seeds")


if __name__ == "__main__":
    main()
