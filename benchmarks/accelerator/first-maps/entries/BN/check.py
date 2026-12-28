"""First-batch checks for printed fixture tags."""

import application


def check(items):
    expected = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert actual == expected
    for item, one, result in zip(items, expected, actual):
        assert type(one) is bytes and type(result) is bytes
        assert len(result) <= 128
        oracle = bytes(c - 32 if 97 <= c <= 122 else c for c in item if c != 32)
        assert result == oracle


def generated(seed, n):
    tags = application.unique(seed, n)
    assert type(tags) is tuple and len(tags) == n
    assert tags == application.unique(seed, n)
    assert len(set(tags)) == n
    for tag in tags:
        assert type(tag) is bytes and 1 <= len(tag) <= 96
        assert all(32 <= c <= 126 for c in tag)
    return tags


def main():
    text = application.label()
    assert type(text) is str and 1 <= len(text) <= 60
    assert all(32 <= ord(c) <= 126 and c != "|" for c in text)
    raw = (b" ", b"  Led 00df034b-0210 ", b"pAr 003A-0100", b"  ",
           b"SPOT-005", b"wash /a.9~", b" ")
    wanted = (b"", b"LED00DF034B-0210", b"PAR003A-0100", b"",
              b"SPOT-005", b"WASH/A.9~", b"")
    assert application.fast(raw) == wanted
    assert tuple(map(application.convert, raw)) == wanted
    check(raw)
    check((bytes(range(32, 127)),) * 4)
    for n in (0, 1, 2, 3, 4, 23, 8192):
        first = generated(1, n)
        second = generated(2, n)
        if n:
            assert first != second
        check(first)
        check(second[::-1])
        check(first[1::2] + second[::2])
        check((first[:2] + second[:3]) * 5)
        check(first[::2] + first[1::2])


if __name__ == "__main__":
    main()
