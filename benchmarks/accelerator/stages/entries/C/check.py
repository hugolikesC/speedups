"""Independent checks for the order generator and rounded display values."""

from fractions import Fraction

import application


def reference(mm):
    inches = Fraction(mm * 10, 254)
    rounded = Fraction(round(inches * 16), 16)
    feet = rounded // 12
    whole = int(rounded % 12)
    part = rounded % 1
    words = [str(feet), "ft"]
    if whole or not part:
        words.append(str(whole))
    if part:
        words.append(str(part))
    words.append("in")
    return " ".join(words)


def compare(items):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == direct
    for expected, line in zip(direct, actual):
        assert type(expected) is type(line) is str
        assert line.isascii() and line.isprintable() and 1 <= len(line) <= 120
    return actual


def labels():
    examples = (
        (25, "0 ft 1 in"),
        (304, "0 ft 11 15/16 in"),
        (305, "1 ft 0 in"),
        (318, "1 ft 1/2 in"),
        (762, "2 ft 6 in"),
        (1524, "5 ft 0 in"),
        (2500, "8 ft 2 7/16 in"),
        (4024, "13 ft 2 7/16 in"),
        (9999, "32 ft 9 11/16 in"),
    )
    assert application.prepare(b"2500mm|order-00000000000098") == 2500
    for mm, label in examples:
        assert application.finish(mm) == label
    sample = tuple(b"%04dmm|order-%014d" % (mm, i + 1)
                   for i, (mm, _) in enumerate(examples))
    assert compare(sample) == tuple(text for _, text in examples)
    # Check the entire fixed-width field, including values outside the pool.
    for start in (0, 5000):
        lengths = range(start, start + 5000)
        records = tuple(b"%04dmm|order-%014d" % (v, v + 1) for v in lengths)
        assert tuple(map(application.prepare, records)) == tuple(lengths)
        assert compare(records) == tuple(map(reference, lengths))


def generated(seed):
    pool = application.make(seed, 8192, 8192)
    by_residue = tuple(map(application.prepare, pool))
    for n, k in ((0, 0), (1, 1), (32, 1), (33, 7), (129, 17), (251, 251),
                 (1024, 63), (8192, 1), (8192, 127), (8192, 8191), (8192, 8192)):
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == n
        assert application.make(seed, n, k) == rows
        assert len(set(rows)) == n
        orders = set()
        sizes = set()
        for i, row in enumerate(rows):
            assert type(row) is bytes and 1 <= len(row) <= 120
            assert all(32 <= byte <= 126 for byte in row)
            field, serial = row.split(b"mm|order-")
            assert len(field) == 4 and field.isdigit()
            assert len(serial) == 14 and serial.isdigit()
            orders.add(serial)
            mm = application.prepare(row)
            assert type(mm) is int and 500 <= mm <= 9499
            assert mm == int(field) == by_residue[i % k]
            sizes.add(mm)
        assert len(orders) == n and len(sizes) == k
        compare(rows)
        compare(rows[1::2] + rows[::2][::-1])
    return pool


if __name__ == "__main__":
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    labels()
    a = generated(1)
    b = generated(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    compare(tuple(a[(197 * i + 5) % 8192] for i in range(8192)))
    compare(a[::2] + b[1::2])
    compare((a[7], b[9], b[9], a[8], a[7]) * 300)
    compare(())
    print("OK  field domain, rounding, residue counts, ordered and mixed batches")
