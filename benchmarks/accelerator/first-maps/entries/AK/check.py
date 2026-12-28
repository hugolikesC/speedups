"""Independent checks of the stock records and packing arithmetic."""

import application


def check_batch(items, expected=None):
    # Use arithmetic division to read the quantity and subtract full cartons.
    if expected is None:
        units = (divmod(row, 65536)[1] for row in items)
        expected = tuple(count - 8 * (count // 8) for count in units)
    single = tuple(map(application.convert, items))
    batch = application.fast(items)
    assert type(batch) is tuple
    assert all(type(x) is int for x in single)
    assert all(type(x) is int for x in batch)
    assert batch == single == expected


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    check_batch((), ())
    # Product 27 has 43 units, enough for five full cartons with three left.
    check_batch((1769515,), (3,))
    check_batch((0, 7, 8, 9, 65535, 65536, 65543, 10**12 - 1, 10**12),
                (0, 7, 0, 1, 7, 0, 7, 7, 0))

    batches = []
    for seed in (1, 2):
        for n in (0, 1, 7, 137, 8192):
            rows = application.unique(seed, n)
            assert type(rows) is tuple and len(rows) == n
            assert all(type(x) is int and 0 <= x <= 10**12 for x in rows)
            assert len(set(rows)) == len({x // 65536 for x in rows}) == n
            assert rows == application.unique(seed, n)
            check_batch(rows)
            check_batch(rows[1::2] + rows[::2])
        batches.append(rows)
    a, b = batches
    assert a != b
    check_batch(a[::-1])
    check_batch((a[0],) * 257)
    check_batch(a[:100] + b[::19] + a[:100][::-1] + b[::19])


if __name__ == "__main__":
    main()
