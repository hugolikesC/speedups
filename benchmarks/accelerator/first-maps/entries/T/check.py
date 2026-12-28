"""Check label construction and ordered conversion for one batch at a time."""

import re
from string import ascii_lowercase, ascii_uppercase

import application


def compare(items):
    expected = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple and all(type(x) is str for x in result)
    assert result == expected
    return result


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    assert compare(()) == ()
    examples = ("h0001-n-101", "H0004-w-832", "h0003-E-712", "H0002-S-207")
    expected = ("H0001-N-101", "H0004-W-832", "H0003-E-712", "H0002-S-207")
    assert compare(examples) == expected
    assert compare(examples[:1] * 47) == (expected[0],) * 47

    pattern = re.compile(r"[Hh]([0-9]{4,7})-([NESWnesw])-([1-8])([0-9]{2})")
    capitals = str.maketrans(ascii_lowercase, ascii_uppercase)
    exports = []
    for seed in (1, 2):
        batch = application.unique(seed, 8192)
        assert type(batch) is tuple and len(batch) == len(set(batch)) == 8192
        for item in batch:
            assert type(item) is str and item.isascii() and item.isprintable()
            assert 1 <= len(item) <= 96
            match = pattern.fullmatch(item)
            assert match and 1 <= int(match[1]) <= 1048576 and 1 <= int(match[4]) <= 32
            single = application.convert(item)
            assert type(single) is str and single == item.translate(capitals)
            assert len(single) <= 128
        assert len(set(compare(batch))) == 8192
        for n in (0, 1, 2, 15, 256, 1025, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == n and items == batch[:n]
            assert items == application.unique(seed, n)
            compare(items)
        compare(batch[1::2] + batch[::2])
        exports.append(batch)
    a, b = exports
    assert a != b
    mixed = a[::7] + b[::-9] + a[:24] * 5 + b[-17:] * 8
    compare(mixed)
    compare(mixed[::-1])


if __name__ == "__main__":
    main()
