"""Check the catalog, the title bytes and equal left and right margins."""

import application


def compare(items):
    expected = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    for values in (expected, actual):
        assert type(values) is tuple and len(values) == len(items)
        assert all(type(x) is int and 0 <= x <= 10**15 for x in values)
    assert actual == expected
    for record, left in zip(items, actual):
        title = record.split(" ", 1)[1]
        right = 480 - (left + 12 * len(title))
        assert right == left
    return actual


def hand():
    first = "U1234567890123 Red vinyl tape 12mm x 5m"
    second = "U1234567890124 Blue paper tape 9mm x 25m"
    third = "U1234567890125 Yellow reflective tape 60mm x 50m"
    assert application.prepare(first) == b"Red vinyl tape 12mm x 5m"
    assert application.finish(b"Red vinyl tape 12mm x 5m") == 96
    assert compare((second, first, third, first)) == (90, 96, 42, 96)
    assert compare(()) == ()
    assert compare((third,)) == (42,)
    assert compare((first,) * 100) == (96,) * 100
    # The physical line width is the only constraint on title layout.
    header = "U0000000000000 "
    titles = tuple(header + "x" * size for size in range(1, 41))
    assert compare(titles) == tuple(range(234, -1, -6))
    assert compare((header + " A  B ",)) == (204,)


def generated(seed):
    catalog = application.make(seed, 8192, 8192)
    master = tuple(map(application.prepare, catalog))
    assert len(set(master)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (33, 7), (129, 17), (513, 257),
                 (8192, 1), (8192, 127), (8192, 8191), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and items == application.make(seed, n, k)
        assert len(items) == len(set(items)) == n
        assert len({row.split(" ", 1)[0] for row in items}) == n
        values = tuple(map(application.prepare, items))
        assert len(set(values)) == k
        for i, (item, value) in enumerate(zip(items, values)):
            assert type(item) is str and item.isascii() and item.isprintable()
            assert 1 <= len(item) <= 120
            unit, text = item.split(" ", 1)
            assert len(unit) == 14 and unit[0] == "U" and unit[1:].isdigit()
            assert type(value) is bytes and 1 <= len(value) <= 40
            assert value == text.encode("ascii") == master[i % k]
        compare(items)
        compare(items[::2] + items[1::2])
    return catalog


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand()
    first, second = generated(1), generated(2)
    assert first != second
    assert application.prepare(first[0]) != application.prepare(second[0])
    mixed = tuple(x for pair in zip(first[::7], second[::-7]) for x in pair)
    compare(mixed[::-1] + mixed + mixed[::3])


if __name__ == "__main__":
    main()
