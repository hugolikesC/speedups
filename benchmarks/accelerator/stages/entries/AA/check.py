"""Independent checks using integer pixel coordinates and tile boundaries."""

import application


def check_batch(items):
    expected = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    assert all(type(x) is int and 1 <= x <= 65536 for x in actual)
    return actual


def hand_cases():
    boxes = (
        b"0000000000000000",  # one pixel
        b"0000000000FF00FF",  # exactly one tile
        b"00FF00FF01000100",  # four pixels straddling two boundaries
        b"00FA0100020002FF",  # three columns by two rows
        b"00000000FFFFFFFF",  # complete canvas
        b"FFFFFFFFFFFFFFFF",  # bottom right pixel
        b"0000000000FF01FF",  # one column by two rows
        b"0000000001FF00FF",  # two columns by one row
    )
    expected = (1, 1, 4, 6, 65536, 1, 2, 2)
    rows = tuple(b"%016X" % i + box for i, box in enumerate(boxes))
    assert tuple(map(application.prepare, rows)) == boxes
    assert tuple(map(application.finish, boxes)) == expected
    assert check_batch(rows) == expected
    assert check_batch(rows[:2] * 17) == (1,) * 34
    assert check_batch((rows[0], rows[5]) * 7) == (1,) * 14
    assert check_batch((rows[0], rows[6])) == (1, 2)
    assert check_batch((rows[0], rows[7])) == (1, 2)
    assert check_batch((rows[4], rows[0], rows[5])) == (65536, 1, 1)
    assert check_batch(rows[::-1] + rows) == expected[::-1] + expected
    assert check_batch(()) == ()


def all_spans():
    # Width grows from 1 to 256 tiles while height falls from 256 to 1.
    rows = tuple(b"%016X0000%04X%04XFFFF" % (i, i * 256, i * 256 + 255)
                 for i in range(256))
    expected = tuple((i + 1) * (256 - i) for i in range(256))
    assert check_batch(rows) == expected
    assert check_batch(rows[::-1]) == expected[::-1]


def check_geometry(box):
    x0, y0, x1, y1 = (int(box[i:i + 4], 16) for i in range(0, 16, 4))
    assert 0 <= x0 <= x1 <= 65535 and 0 <= y0 <= y1 <= 65535
    # Round the exclusive end up to a tile boundary and the start down.
    w = (x1 + 256) // 256 - x0 // 256
    h = (y1 + 256) // 256 - y0 // 256
    value = application.finish(box)
    assert type(value) is int and value == w * h


def generated(seed):
    full = application.make(seed, 8192, 8192)
    pool = tuple(map(application.prepare, full))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (513, 256),
                 (8192, 1), (8192, 127), (8192, 8191), (8192, 8192)):
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == application.make(seed, n, k)
        assert len({row[:16] for row in rows}) == n
        boxes = tuple(map(application.prepare, rows))
        assert len(set(boxes)) == k
        for i, (row, box) in enumerate(zip(rows, boxes)):
            assert type(row) is bytes and len(row) == 32
            assert all(ch in b"0123456789ABCDEF" for ch in row)
            assert type(box) is bytes and len(box) == 16
            assert box == row[16:] == pool[i % k]
            check_geometry(box)
        check_batch(rows)
        check_batch(rows[::2] + rows[1::2][::-1])
    return full


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    hand_cases()
    all_spans()
    a, b = generated(1), generated(2)
    assert set(a).isdisjoint(b)
    mixed = a[::37] + b[::-19]
    check_batch(mixed[::-1] + mixed[1::2] + mixed + (a[0],) * 97)


if __name__ == "__main__":
    main()
