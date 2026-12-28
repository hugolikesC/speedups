"""Check the generated fixtures and independently parse the scores as decimals."""

import re

import application


def _verify(items):
    expected = []
    for row in items:
        home, away = row.split()[1].split(b"-")
        expected.append(int(home) - int(away))
    plain = tuple(map(application.convert, items))
    batch = application.fast(items)
    for result in (plain, batch):
        assert type(result) is tuple
        assert all(type(value) is int and abs(value) < 2**62 for value in result)
        assert result == tuple(expected)


def _generated(seed, n):
    rows = application.unique(seed, n)
    assert rows == application.unique(seed, n)
    assert type(rows) is tuple and len(rows) == len(set(rows)) == n
    assert len({row[:5] for row in rows}) == n
    assert len({row[6:11] for row in rows}) == n
    for row in rows:
        assert type(row) is bytes and len(row) == 15
        assert re.fullmatch(rb"E[0-9]{4}-W[0-9]{4} [0-9]-[0-9]", row)
    _verify(rows)
    return rows


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    sample = (b"E0017-W0294 3-1", b"E4025-W5612 0-4",
              b"E0132-W1239 2-2", b"E9999-W0000 9-0")
    expected = (2, -4, 0, 9)
    assert tuple(map(application.convert, sample)) == expected
    assert application.fast(sample * 3) == expected * 3
    _verify(())
    _verify(sample[1:2] * 37)
    _verify(sample * 4 + sample[:1])
    for n in (0, 1, 7, 8, 39, 8192):
        a = _generated(1, n)
        b = _generated(2, n)
        if n:
            assert a != b
        _verify(a[::-1])
        _verify(b[::2] + b[1::2])
        _verify(a[:17] + b[-13:] + a[:17] + b[:2] * 5)


if __name__ == "__main__":
    main()
