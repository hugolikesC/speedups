"""Check generated markers, frame rounding, page layout and batch ordering."""

from fractions import Fraction
from math import floor

from application import convert, fast, label, unique


def reference(source):
    seconds = Fraction(source, 44100)
    frame = floor(seconds * 48000 + Fraction(1, 2))
    bin_number = frame * 100 // 48000
    header_count = 1 + bin_number // 256
    return 64 + 32 * header_count + 8 * bin_number


def check_batch(items):
    before = tuple(list(items))
    actual = fast(items)
    basic = tuple(map(convert, items))
    assert items == before
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(x) is int and abs(x) < 2**62 for x in actual)
    assert all(type(x) is int for x in basic)
    assert actual == basic == tuple(map(reference, items))


def check():
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    # Last record on page zero and first record on pages one and two.
    for frame, expected in (
        (0, 96), (440, 96), (441, 104), (442, 104),
        (112455, 2136), (112895, 2136), (112896, 2176),
        (113337, 2184), (225792, 4256),
    ):
        assert convert(frame) == expected
        assert fast((frame,)) == (expected,)

    for n in (0, 1, 17, 63, 64, 257, 8192):
        for seed in (1, 2):
            markers = unique(seed, n)
            assert type(markers) is tuple and len(markers) == n
            assert markers == unique(seed, n)
            assert len(set(markers)) == n
            assert all(type(x) is int and 0 <= x <= 10**12 for x in markers)
            check_batch(markers)
            check_batch(markers[::-1])
        if n:
            assert unique(1, n) != unique(2, n)

    for column in (0, 1, 255, 256, 511, 512, 2**31):
        check_batch(tuple(441 * column + r for r in range(441)))
    check_batch((10**12, 0, 10**12 - 1, 10**12, 441, 0))
    first, second = unique(1, 113), unique(2, 109)
    mixed = first[::2] + second[::-1] + first[1::2]
    check_batch(mixed)
    check_batch((441,) * 64)
    check_batch((112896, 440, 441, 0, 441) * 100)
    check_batch((0,) * 16 + mixed + (0,) * 16)
    check_batch(mixed[:16] + (0,) * 8192 + mixed[-16:])
    check_batch(mixed * 4)
    check_batch(())


if __name__ == "__main__":
    check()
