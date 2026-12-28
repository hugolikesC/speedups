"""Independent page enumeration and end-to-end checks."""

import application


def pages(text):
    result = set()
    if text:
        for token in text.split(b","):
            limits = token.split(b"-")
            assert len(limits) in (1, 2)
            assert all(number.isdigit() for number in limits)
            first, last = int(limits[0]), int(limits[-1])
            assert 1 <= first <= last <= 768
            result.update(range(first, last + 1))
    return result


def reference(item):
    assigned, covered = item.split(b";")
    return len(pages(assigned) - pages(covered))


def verify(items):
    expected = tuple(map(reference, items))
    direct = tuple(map(application.convert, items))
    fast = application.fast(items)
    assert type(fast) is tuple
    assert all(type(x) is int and abs(x) < 2**62 for x in direct)
    assert all(type(x) is int and abs(x) < 2**62 for x in fast)
    assert fast == direct == expected


def generated(seed, n):
    items = application.unique(seed, n)
    assert type(items) is tuple and len(items) == n
    assert len(set(items)) == n and items == application.unique(seed, n)
    for item in items:
        assert type(item) is bytes and 1 <= len(item) <= 96
        assert all(32 <= value <= 126 for value in item)
    return items


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    examples = (
        (b"1-9,7-14,20;3-4,14,99", 12),
        (b"12-18,3-5,12;1-50", 0),
        (b"768,1,768,10-10;2-9,11-767", 3),
        (b"1-768;2-767", 2),
        (b"501-503,1-3,502;502,1,14", 4),
        (b"12-15;", 4),
        (b";6,5-22", 0),
        (b";", 0),
    )
    for item, answer in examples:
        assert reference(item) == application.convert(item) == answer
        verify((item,))
    verify(tuple(item for item, _ in examples))
    verify(())
    for n in (0, 1, 3, 17, 131, 8192):
        first = generated(1, n)
        second = generated(2, n)
        if n:
            assert first != second
        verify(first)
        verify(second[::-1])
    mixed = first[::31] + second[::27]
    verify(mixed[1::2] + mixed[::2])
    verify(mixed + mixed[::-1] + mixed[:10] * 7)
    verify((first[-1],) * 200)
    verify((b"4-12;6-8", b"6-8;4-12", b"4-12;4-12", b"4-12;6-8"))
    print("Page counts agree for hand cases, both full sets and mixed batches.")


if __name__ == "__main__":
    main()
