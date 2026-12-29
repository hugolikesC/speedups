"""Independent field, line capacity and batch order checks."""

import application


def check_batch(items, expected):
    ordinary = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple
    for result in (ordinary, actual):
        assert result == expected
        assert all(type(x) is int and 0 <= x <= 10**15 for x in result)


def hand_cases():
    items = (
        "D0000000035 P0007 S1 H=00999",
        "D0000000035 P0007 S2 H=01000",
        "D0000000035 P0007 S3 H=01001",
        "D0000000035 P0007 S4 H=27843",
        "D0000000035 P0008 S1 H=27843",
        "D0000000035 P0008 S2 H=00000",
        "D0000000035 P0008 S3 H=99999",
    )
    assert application.prepare(items[3]) == b"27843"
    assert application.finish(b"27843") == 27
    check_batch(items, (0, 1, 1, 27, 27, 0, 99))
    check_batch((), ())


def all_heights():
    # Every legal decimal field, with each group sharing a line count.
    for lines in range(100):
        items = tuple(f"D0000000100 P{r + 1:04d} S1 H={lines:02d}{r:03d}"
                      for r in range(1000))
        check_batch(items, (lines,) * 1000)


def check_generation(seed):
    full = application.make(seed, 8192, 8192)
    pool = tuple(map(application.prepare, full))
    cases = ((0, 0), (1, 1), (32, 1), (129, 17), (129, 129), (251, 17),
             (8192, 127), (8192, 8191), (8192, 8192))
    for n, k in cases:
        records = application.make(seed, n, k)
        assert type(records) is tuple and len(records) == len(set(records)) == n
        assert records == application.make(seed, n, k)
        assert len({record.rpartition(" H=")[0] for record in records}) == n
        fields = tuple(map(application.prepare, records))
        assert len(fields) == n and len(set(fields)) == k
        for i, (record, field) in enumerate(zip(records, fields)):
            assert type(record) is str and 1 <= len(record) <= 120
            assert record.isascii() and record.isprintable()
            digits = record.rsplit(" H=", 1)[1]
            assert len(digits) == 5 and digits.isdigit()
            assert type(field) is bytes and field == digits.encode("ascii")
            assert field == pool[i % k]
            capacity = application.finish(field)
            assert 1000 * capacity <= int(digits) < 1000 * (capacity + 1)
        expected = tuple(int(field) // 1000 for field in fields)
        check_batch(records, expected)
        check_batch(records[1::2] + records[::2], expected[1::2] + expected[::2])
    return full


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    hand_cases()
    all_heights()
    a, b = check_generation(1), check_generation(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    mixed = tuple(row for pair in zip(a[::8], b[::-8]) for row in pair)
    repeated = mixed[-1:] * 9 + mixed[::-1] + mixed[::3] + mixed[:1] * 4
    for items in (mixed, repeated):
        check_batch(items, tuple(int(row.rpartition("=")[2]) // 1000 for row in items))
    print("Passed hand cases, full height domain, generator invariants and ordered batches.")


if __name__ == "__main__":
    main()
