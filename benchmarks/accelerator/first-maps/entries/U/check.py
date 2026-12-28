"""Standalone checks for the reading list import."""

import application


def expected(code):
    return bytes(c - 32 if 97 <= c <= 122 else c for c in code)


def verify(items):
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(value) is bytes and len(value) <= 128 for value in actual)
    assert actual == tuple(map(application.convert, items))
    assert actual == tuple(map(expected, items))


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    hand = (
        (b"North/book-00000000012345", b"NORTH/BOOK-00000000012345"),
        (b"central/Map-00000000020001", b"CENTRAL/MAP-00000000020001"),
        (b"WEST/ZINE-00000000020100", b"WEST/ZINE-00000000020100"),
    )
    for raw, target in hand:
        assert application.convert(raw) == target
    assert application.fast(tuple(raw for raw, _ in hand)) == tuple(v for _, v in hand)
    verify(())
    batches = []
    for seed in (1, 2):
        for n in (0, 1, 7, 16, 97, 8192):
            codes = application.unique(seed, n)
            assert type(codes) is tuple and len(codes) == n
            assert codes == application.unique(seed, n)
            assert len(set(codes)) == n
            for code in codes:
                assert type(code) is bytes and 1 <= len(code) <= 96
                assert all(32 <= c <= 126 for c in code)
                prefix, serial = code.split(b"-")
                assert prefix.count(b"/") == 1 and serial.isdigit() and len(serial) == 14
            verify(codes)
        batches.append(codes)
    left, right = batches
    assert set(left).isdisjoint(right)
    verify(left[::-1])
    mixed = right[1:300:2] + left[:95][::-1]
    verify(mixed[::2] + mixed[1::2] + mixed[40:80] * 3)
    for n in (1, 15, 16, 17, 8192):
        verify((left[3],) * n)
    # The first, middle and last codes match, but an interior code differs.
    verify((left[3],) * 6 + (right[4],) + (left[3],) * 20)


if __name__ == "__main__":
    main()
