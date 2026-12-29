"""Compare the first-request implementation with direct and per-carton totals."""

from math import ceil

import application as app


def _per_carton(quantity):
    # Independently pack one box at a time, comparing half-kilogram bands.
    total = 0
    while quantity:
        count = min(quantity, 500)
        if count <= 25:
            height, tare = 3, 80
        elif count <= 100:
            height, tare = 8, 130
        elif count <= 250:
            height, tare = 17, 220
        else:
            height, tare = 32, 340
        by_mass = ceil((15 * count + tare) / 500)
        by_volume = ceil(32 * 24 * height / 2500)
        total += 500 * max(by_mass, by_volume)
        quantity -= count
    return total


def _compare(items):
    expected = tuple(map(app.finish, map(app.prepare, items)))
    result = app.fast(items)
    assert type(result) is tuple and len(result) == len(items)
    for values in (expected, result):
        assert all(type(x) is int and 0 <= x <= 10**15 for x in values)
    assert result == expected
    return result


def _boundaries():
    examples = (
        (0, 0), (1, 500), (25, 500), (26, 1500), (91, 1500), (92, 2000),
        (100, 2000), (101, 3000), (250, 4000), (251, 5000),
        (344, 5500), (345, 6000), (499, 8000), (500, 8000),
        (501, 8500), (526, 9500), (592, 10000), (1000, 16000),
        (99999, 1600000),
    )
    records = tuple(b"PACK %014d QTY=%05d" % (i, q) for i, (q, _) in enumerate(examples))
    assert tuple(map(app.prepare, records)) == tuple(q for q, _ in examples)
    assert _compare(records) == tuple(grams for _, grams in examples)

    # Every possible final carton, both alone and following a full carton.
    records = tuple(b"PACK %014d QTY=%05d" % (1001 - q, q) for q in range(1001))
    totals = tuple(map(_per_carton, range(1001)))
    assert _compare(records) == totals
    assert _compare(records[::-1]) == totals[::-1]


def _generated(seed):
    complete = app.make(seed, 8192, 8192)
    pool = tuple(map(app.prepare, complete))
    assert len(pool) == len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (511, 257),
                 (8192, 127), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == app.make(seed, n, k)
        assert len({row[5:19] for row in rows}) == n
        prepared = tuple(map(app.prepare, rows))
        assert len(set(prepared)) == k
        for i, (row, value) in enumerate(zip(rows, prepared)):
            assert type(row) is bytes and len(row) == 29
            assert row[:5] == b"PACK " and row[5:19].isdigit()
            assert row[19:24] == b" QTY=" and row[24:].isdigit()
            assert type(value) is int and 0 <= value <= 10**15
            assert value == int(row[24:]) == pool[i % k]
        _compare(rows)
        _compare(rows[1::2] + rows[::2])
    return complete


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    _boundaries()
    first, second = _generated(1), _generated(2)
    assert first != second and app.prepare(first[0]) != app.prepare(second[0])
    _compare(first[::-1])
    _compare((first[-1],) * 119)
    # The same ticket numbers can be reissued with corrected quantities.
    _compare(app.make(1, 32, 1) + first[:32])
    mixed = first[::31] + second[::-27] + first[::31]
    assert _compare(mixed[::-1]) == _compare(mixed)[::-1]


if __name__ == "__main__":
    main()
