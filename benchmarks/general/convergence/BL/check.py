"""Check chronological replay, the room-credit rules and the output contract."""

from itertools import product

from workload import cases, special


def _reference(table, histories):
    final = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        final.append(state)
    return tuple(final)


def _verify(label, table, histories):
    expected = _reference(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    return result, expected


def main():
    saved = []
    first = cases(1)
    assert type(first) is dict and len(first) == 1
    label, (table, original) = next(iter(first.items()))
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in ' -' for c in label)
    assert type(table) is tuple and len(table) == 5
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 161
        for state, new in enumerate(row):
            assert new == (160 if event == 4 else max(0, state - event))

    for seed in (1, 2):
        suite = cases(seed)
        assert type(suite) is dict and tuple(suite) == (label,)
        pair = suite[label]
        assert type(pair) is tuple and len(pair) == 2 and pair[0] == table
        histories = pair[1]
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        assert suite == cases(seed)
        assert seed == 1 or histories != original
        for item in histories:
            assert type(item) is tuple and len(item) == 2
            state, events = item
            assert type(state) is int and 0 <= state < 161
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 5 for e in events)
        total = sum(len(events) for _, events in histories)
        resets = sum(events.count(4) for _, events in histories)
        assert 32768 <= total <= 262144
        saved.append(_verify(label, table, histories))
        saved.append(_verify(label, table, histories[::-1]))
        print(seed, len(histories), 'histories', total, 'events', resets, 'resets')

    saved.append(_verify(label, table, ()))
    for event in (b'', b'\x00', b'\x01', b'\x02', b'\x03', b'\x04'):
        for lo in (0, 81):
            batch = tuple((s, event) for s in range(lo, min(161, lo+81)))
            saved.append(_verify(label, table, batch))
    for state in (0, 1, 5, 159, 160):
        batch = tuple((state, bytes(seq)) for seq in product(range(5), repeat=3))
        saved.append(_verify(label, table, batch))
    edge = ((5, bytes((3, 3, 4, 2, 0, 1))), (5, bytes((3, 3))),
            (0, b'\x04' * 65536), (160, b'\x01' * 65536), (3, b''), (0, b'\x04'))
    saved.append(_verify(label, table, edge))
    assert saved[-1][0] == (157, 0, 160, 0, 3, 160)
    assert all(answer == expected for answer, expected in saved)
    print('ok')


if __name__ == '__main__':
    main()
