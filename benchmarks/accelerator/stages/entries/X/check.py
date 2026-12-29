"""Check every section address and the generation and batch contracts."""

import application


def verify(items, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    batch = application.fast(items)
    assert type(batch) is tuple and len(batch) == len(items)
    assert all(type(x) is int and 0 <= x < 10000 for x in direct)
    assert all(type(x) is int for x in batch)
    assert direct == batch
    if expected is not None:
        assert batch == expected


def fixed_cases():
    verify((), ())
    # Row 07 is 92 rows down from the top. Column 12 stays unchanged.
    cases = (
        (b"0712/10045/0031", "0712", 9212),
        (b"9900/10045/0043", "9900", 0),
        (b"9999/20001/0068", "9999", 99),
        (b"0000/20001/0040", "0000", 9900),
        (b"0099/10102/0011", "0099", 9999),
        (b"0712/10103/0001", "0712", 9212),
    )
    for item, text, index in cases:
        assert application.prepare(item) == text
        assert application.finish(text) == index
        verify((item,), (index,))
    verify(tuple(item for item, _, _ in cases), tuple(index for _, _, index in cases))

    # Walk each atlas row from left to right, starting at the top.
    sections = tuple(b"%02d%02d/12345/%04d" % (row, col, row * 100 + col)
                     for row in range(99, -1, -1) for col in range(100))
    verify(sections, tuple(range(10000)))


def generator_cases(seed):
    full = application.make(seed, 8192, 8192)
    labels = tuple(map(application.prepare, full))
    assert len(set(labels)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (33, 32), (129, 17), (511, 29),
                 (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == n
        assert items == application.make(seed, n, k)
        assert len(set(items)) == n
        values = tuple(map(application.prepare, items))
        assert len(set(values)) == k
        for i, (item, value) in enumerate(zip(items, values)):
            assert type(item) is bytes and 1 <= len(item) <= 120
            assert all(32 <= byte <= 126 for byte in item)
            assert type(value) is str and len(value) == 4
            assert value.isascii() and value.isdigit()
            assert value.encode("ascii") == item.partition(b"/")[0]
            assert value == labels[i % k]
        verify(items)
        verify(items[1::2] + items[::2][::-1])
    return full


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    fixed_cases()
    first, second = generator_cases(1), generator_cases(2)
    assert first != second
    shared = {application.prepare(item): item for item in first}
    other = next(item for item in second if application.prepare(item) in shared)
    original = shared[application.prepare(other)]
    assert original != other
    verify((other, original, original, other) * 13)
    mixed = first[350:370] + second[::43] + first[355:415] + second[-5:]
    verify(mixed)
    verify(mixed[::-1])
    print("Passed all atlas addresses, generation, permutations and mixed records.")


if __name__ == "__main__":
    main()
