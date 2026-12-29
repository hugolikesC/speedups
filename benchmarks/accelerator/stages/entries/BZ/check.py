"""Check the two stages, the coordinate encoding and the first-batch path."""

import application


def check_batch(items):
    expected = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    assert all(type(name) is str for name in actual)
    return expected


def examples():
    cases = (
        (b"001,001/000,000", "001,001", "A1"),
        (b"026,009/255,255", "026,009", "Z9"),
        (b"027,014/079,211", "027,014", "AA14"),
        (b"052,100/001,002", "052,100", "AZ100"),
        (b"053,007/000,064", "053,007", "BA7"),
        (b"512,512/255,000", "512,512", "SR512"),
        (b"027,014/001,000", "027,014", "AA14"),
    )
    for item, cell, name in cases:
        assert application.prepare(item) == cell
        assert application.finish(cell) == name
    items = tuple(case[0] for case in cases)
    assert check_batch(items) == tuple(case[2] for case in cases)
    check_batch(items[::-1] + items + items[:2] * 11)
    assert check_batch(()) == ()


def check_point(item, cell, name):
    assert type(item) is bytes and len(item) == 15 and item[3::4] == b",/,"
    fields = (item[:3], item[4:7], item[8:11], item[12:])
    assert all(field.isdigit() for field in fields)
    column, row, x, y = map(int, fields)
    assert 1 <= column <= 512 and 1 <= row <= 512
    assert 0 <= x <= 255 and 0 <= y <= 255
    assert type(cell) is str and cell == f"{column:03d},{row:03d}"
    assert type(name) is str and 1 <= len(name) <= 120
    assert name.isascii() and name.isprintable()

    # Decode the column letters independently using their one-based weights.
    decoded = 0
    i = 0
    while i < len(name) and "A" <= name[i] <= "Z":
        decoded = 26 * decoded + ord(name[i]) - ord("A") + 1
        i += 1
    assert decoded == column and name[i:] == str(row)


def generated(seed):
    basis = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (513, 257),
                 (811, 810), (8192, 1), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        cells = tuple(map(application.prepare, items))
        assert len(set(cells)) == k
        names = check_batch(items)
        for i, item in enumerate(items):
            assert cells[i] == basis[i % k]
            check_point(item, cells[i], names[i])
        check_batch(items[1::2] + items[::2])


def axes():
    # Exercise every legal row and column with shared axes and unrelated pixels.
    across = tuple(b"%03d,007/255,000" % i for i in range(1, 513))
    down = tuple(b"027,%03d/000,255" % i for i in range(512, 0, -1))
    items = across + down
    for item, name in zip(items, check_batch(items)):
        check_point(item, application.prepare(item), name)


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    examples()
    axes()
    generated(1)
    generated(2)
    a = application.make(1, 129, 17)
    b = application.make(2, 129, 17)
    assert a != b
    check_batch(a[::-1] + b + a + b[1::2])
    check_batch(b[:1] * 256)
    check_batch(a)


if __name__ == "__main__":
    main()
    print("All checks passed")
