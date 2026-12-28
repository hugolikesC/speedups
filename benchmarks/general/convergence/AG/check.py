"""Run python3 -B check.py in this directory."""

from workload import cases, special


def replay(table, initial, events):
    state = initial
    for event in events:
        state = table[event][state]
    return state


def verify(label, table, histories):
    expected = tuple(replay(table, s, events) for s, events in histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple
    assert all(type(s) is int and 0 <= s < 256 for s in actual)
    assert actual == expected
    return actual, expected


def main():
    saved = []
    first = cases(1)
    second = cases(2)
    assert type(first) is type(second) is dict
    assert len(first) == 1 and tuple(first) == tuple(second)
    label, = first
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in ' -' for c in label)
    table, ordinary = first[label]
    assert table == second[label][0] and ordinary != second[label][1]
    assert type(table) is tuple and len(table) == 16

    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 256 and len(set(row)) == 128
        bit = 1 << (event % 8)
        for s, result in enumerate(row):
            assert result == (s | bit if event >= 8 else s & ~bit)

    for seed, data in ((1, first), (2, second)):
        assert data == cases(seed)
        assert type(data[label]) is tuple
        rows, histories = data[label]
        assert type(rows) is tuple and all(type(row) is bytes for row in rows)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        assert 32768 <= sum(len(e) for _, e in histories) <= 262144
        for pair in histories:
            s, events = pair
            assert type(pair) is tuple and type(s) is int and 0 <= s < 256
            assert type(events) is bytes and len(events) <= 65536
            assert all(event < len(table) for event in events)
        saved.append(verify(label, rows, histories))
        print('seed', seed, 'histories', len(histories),
              'events', sum(len(e) for _, e in histories))

    saved.append(verify(label, table, ()))
    saved.append(verify(label, table, tuple((s, b'') for s in range(256))))
    for event in range(16):
        saved.append(verify(label, table, tuple((s, bytes([event])) for s in range(256))))
    for initial in (0, 85, 170, 255):
        for a in range(16):
            verify(label, table, tuple((initial, bytes([a, b])) for b in range(16)))

    reports = bytes([8, 8, 2, 15, 7, 9, 10, 1])
    edge = ((0, reports), (255, reports), (0, reports),
            (213, bytes(range(8))), (112, bytes(range(8, 16))),
            (255, bytes([0]) * 65536), (0, bytes([15]) + bytes([8, 0]) * 200))
    saved.append(verify(label, table, edge))
    assert saved[-1][0] == (5, 125, 5, 0, 255, 254, 128)
    assert all(actual == expected for actual, expected in saved)
    print('OK')


if __name__ == '__main__':
    main()
