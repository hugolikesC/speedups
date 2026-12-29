"""Check the section export, its geometry and replay in arbitrary order."""

import application as app


def printable(value, kind, limit=120):
    assert type(value) is kind and 1 <= len(value) <= limit
    text = value.decode('ascii') if kind is bytes else value
    assert text.isascii() and text.isprintable()


def batch(items):
    direct = tuple(map(app.finish, map(app.prepare, items)))
    result = app.fast(items)
    assert type(result) is tuple and result == direct
    for slow, fast in zip(direct, result):
        printable(slow, str)
        assert type(fast) is str
    return result


def examples():
    rows = (
        (b'0000000001.0001|612 54 54 2 18|792 54 54 12',
         '612 54 54 2 18|792 54 54 12',
         '2 columns 243.0 pt wide, 18 pt apart. 57 lines per column at 12 pt, 0 pt spare.'),
        (b'0000000001.0002|432 36 54 1 00|648 45 63 14',
         '432 36 54 1 00|648 45 63 14',
         '1 column 342 pt wide. 38 lines per column at 14 pt, 8 pt spare.'),
        (b'0000000002.0003|595 54 45 3 12|842 63 36 16',
         '595 54 45 3 12|842 63 36 16',
         '3 columns 157.3 pt wide, 12 pt apart. 46 lines per column at 16 pt, 7 pt spare.'),
        (b'0000000002.0004|612 54 54 2 18|792 45 63 16',
         '612 54 54 2 18|792 45 63 16',
         '2 columns 243.0 pt wide, 18 pt apart. 42 lines per column at 16 pt, 12 pt spare.'),
        (b'0000000002.0005|612 36 36 2 12|792 54 54 12',
         '612 36 36 2 12|792 54 54 12',
         '2 columns 264.0 pt wide, 12 pt apart. 57 lines per column at 12 pt, 0 pt spare.'),
        # A wider four-column proof outside the generated paper and style pool.
        (b'0000000001.0006|720 40 40 4 20|1008 50 50 18',
         '720 40 40 4 20|1008 50 50 18',
         '4 columns 145.0 pt wide, 20 pt apart. 50 lines per column at 18 pt, 8 pt spare.'),
    )
    for item, spec, text in rows:
        assert app.prepare(item) == spec
        assert app.finish(spec) == text
    items = tuple(row[0] for row in rows)
    wanted = tuple(row[2] for row in rows)
    assert batch(items + items[::-1]) == wanted + wanted[::-1]


def generated(seed):
    pool = app.make(seed, 8192, 8192)
    styles = tuple(map(app.prepare, pool))
    assert len(set(styles)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (67, 66),
                 (513, 35), (8192, 127), (8192, 8192)):
        items = app.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == app.make(seed, n, k)
        prepared = tuple(map(app.prepare, items))
        assert len(set(prepared)) == k
        for i, (item, spec) in enumerate(zip(items, prepared)):
            printable(item, bytes)
            printable(spec, str)
            tag, actual = item.decode('ascii').split('|', 1)
            assert tag == f'{seed:010d}.{i + 1:04d}'
            assert spec == actual == styles[i % k]
        answers = batch(items)
        assert batch(items[1::2] + items[::2]) == answers[1::2] + answers[::2]
    return pool


def check():
    name = app.label()
    printable(name, str, 60)
    assert '|' not in name
    examples()
    first, second = generated(1), generated(2)
    assert app.prepare(first[0]) != app.prepare(second[0])
    mixed = first[::-17] + second[::13] + first[:97] * 3
    saved = batch(mixed)
    assert batch(()) == ()
    assert batch((first[0],) * 64) == (app.finish(app.prepare(first[0])),) * 64
    assert batch(mixed[::-1]) == saved[::-1]


if __name__ == '__main__':
    check()
    print('Section layout checks passed.')
