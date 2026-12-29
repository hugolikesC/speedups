"""Check the records, conversions and batch order without using a cache."""

from decimal import Decimal, ROUND_HALF_UP

import application


def _independent(record):
    serial, fields = record.split()
    assert serial[0] == "C" and len(serial) == 15 and serial[1:].isdigit()
    parts = fields.split(",")
    assert tuple(map(len, parts)) == (4, 4, 4, 5)
    assert all(field.isdigit() and int(field) > 0 for field in parts)
    a, b, c, grams = map(Decimal, parts)
    caption = " x ".join(f"{side / 10:.1f}" for side in (a, b, c))
    litres = (a * b * c / 1000000).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{caption} cm, {litres:.2f} L, {grams / 1000:.3f} kg"


def _compare(records):
    keys = tuple(map(application.prepare, records))
    assert all(type(key) is bytes and len(key) == 20 and
               key == record.split()[1].encode("ascii")
               for record, key in zip(records, keys))
    direct = tuple(map(application.finish, keys))
    actual = application.fast(records)
    assert type(actual) is tuple and actual == direct
    for result in (direct, actual):
        assert all(type(s) is str and s.isascii() and s.isprintable()
                   and 1 <= len(s) <= 120 for s in result)
    return keys, actual


def _hand():
    # A 250 by 125 by 100 mm carton occupies 3.125 L, rounded up to 3.13.
    cases = (
        ("0400,0300,0250,01250", "40.0 x 30.0 x 25.0 cm, 30.00 L, 1.250 kg"),
        ("0250,0125,0100,00307", "25.0 x 12.5 x 10.0 cm, 3.13 L, 0.307 kg"),
        ("0250,0125,0100,10001", "25.0 x 12.5 x 10.0 cm, 3.13 L, 10.001 kg"),
        ("0305,0205,0105,01000", "30.5 x 20.5 x 10.5 cm, 6.57 L, 1.000 kg"),
        ("9999,9999,9999,99999", "999.9 x 999.9 x 999.9 cm, 999700.03 L, 99.999 kg"),
    )
    rows = tuple(f"C{i:014d} {fields}" for i, (fields, _) in enumerate(cases, 1))
    keys, lines = _compare(rows)
    assert keys[0] == b"0400,0300,0250,01250"
    assert lines == tuple(text for _, text in cases)
    _compare(rows[1:] + rows[::-1] + rows[:3])


def _seed(seed):
    full = application.make(seed, 8192, 8192)
    assert type(full) is tuple and len(full) == len(set(full)) == 8192
    assert full == application.make(seed, 8192, 8192)
    pool, expected = _compare(full)
    assert len(set(pool)) == len(set(expected)) == 8192
    assert len({key[:14] for key in pool}) == 16
    assert expected == tuple(map(_independent, full))
    for n, k in ((0, 0), (1, 1), (32, 1), (16, 16), (37, 16), (129, 17),
                 (513, 61), (8192, 127), (8192, 8192)):
        records = full if k == 8192 else application.make(seed, n, k)
        assert type(records) is tuple and len(records) == len(set(records)) == n
        assert records == application.make(seed, n, k)
        assert len({s.split()[0] for s in records}) == n
        assert all(type(s) is str and s.isascii() and s.isprintable()
                   and 1 <= len(s) <= 120 for s in records)
        keys, lines = (pool, expected) if k == 8192 else _compare(records)
        assert len(set(keys)) == k
        assert all(keys[i] == pool[i % k] and lines[i] == expected[i % k]
                   for i in range(n))
        shuffled = records[::2] + records[1::2][::-1]
        assert application.fast(shuffled) == lines[::2] + lines[1::2][::-1]
    return full


def main():
    label = application.label()
    assert type(label) is str and len(label) in range(1, 61)
    assert label.isascii() and label.isprintable() and "|" not in label
    _hand()
    a, b = _seed(1), _seed(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    mixed = a[::29] + b[::-17]
    _compare(mixed + mixed[::-1] + a[:7] * 3)
    _compare((b[-1],) * 50)
    assert application.fast(()) == ()


if __name__ == "__main__":
    main()
