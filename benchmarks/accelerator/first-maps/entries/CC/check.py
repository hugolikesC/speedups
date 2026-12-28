"""Check portability of the catalog format and exact signed stock balances."""

import application


def _check(items, expected):
    before = tuple(list(items))
    plain = tuple(map(application.convert, items))
    result = application.fast(items)
    assert items == before
    assert type(result) is tuple
    assert plain == expected == result
    for values in (plain, result):
        assert all(type(value) is int and abs(value) < 2**62 for value in values)


def _hand():
    rows = (
        b"P0000000000001|12|014/003 021/007 000/002 008/000 005/002",
        b"P0000000000002|06|000/001 003/007 010/011 000/002 006/005",
        b"P0000000000003|01|000/000 321/123 123/321 050/050 000/000",
        b"P0000000000004|99|999/000 999/000 999/000 999/000 999/000",
        b"P0000000000004|99|000/999 000/999 000/999 000/999 000/999",
    )
    # The first product has 48 cases on hand and 14 committed, with 12 units per case.
    answers = (408, -42, 0, 494505, -494505)
    _check((), ())
    _check(rows, answers)
    _check(rows[::-1], answers[::-1])
    _check(rows[1:2] * 31, (-42,) * 31)
    _check(rows + rows[:2] + rows, answers + answers[:2] + answers)


def _expected(record):
    assert type(record) is bytes and len(record) == 57
    assert all(32 <= x <= 126 for x in record)
    assert record[:1] == b"P" and record[1:14].isdigit()
    assert record[14:15] == record[17:18] == b"|"
    assert record[15:17].isdigit() and 1 <= int(record[15:17]) <= 99
    assert record[21::8] == b"/////" and record[25::8] == b"    "
    stock = [record[i:i+3] for i in range(18, 57, 8)]
    booked = [record[i:i+3] for i in range(22, 57, 8)]
    assert all(token.isdigit() for token in stock + booked)
    return int(record[15:17]) * (sum(map(int, stock)) - sum(map(int, booked)))


def _catalog(seed):
    for n in (0, 1, 2, 19, 257, 8192):
        rows = application.unique(seed, n)
        assert type(rows) is tuple and len(rows) == n
        assert rows == application.unique(seed, n)
        assert len(set(rows)) == len({row[:14] for row in rows}) == n
        answers = tuple(map(_expected, rows))
        _check(rows, answers)
    return rows


if __name__ == "__main__":
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60 and "|" not in name
    assert name.isascii() and name.isprintable()
    _hand()
    a, b = _catalog(1), _catalog(2)
    assert set(a).isdisjoint(b)
    mixed = a[17:73:2] + b[80:10:-3] + a[17:73:2] + b[:5] * 4
    _check(mixed, tuple(map(_expected, mixed)))
