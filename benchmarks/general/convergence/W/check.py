"""Differential checks for the catalogue page-fill calculation."""

from itertools import product

from workload import cases, special


def paginate(initial, events):
    used = initial
    for event in events:
        height = event + 1
        if 48 - used < height:
            used = 0
        used += height
    return used


def verify(label, table, histories):
    expected = tuple(paginate(start, events) for start, events in histories)
    got = special(label, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected
    return got, expected


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
        label, = batch
        assert type(label) is str and label == 'catalogue-pagination'
        pair = batch[label]
        assert type(pair) is tuple and len(pair) == 2
        table, histories = pair
        assert type(table) is tuple and len(table) == 36
        for code, row in enumerate(table):
            assert type(row) is bytes and len(row) == 49
            assert max(row) < 49 and len(set(row)) > 1
            assert row == bytes(paginate(s, bytes((code,))) for s in range(49))
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for history in histories:
            assert type(history) is tuple and len(history) == 2
            start, events = history
            assert type(start) is int and 0 <= start <= 48
            assert type(events) is bytes and len(events) <= 65536
            assert all(c < len(table) for c in events)
        total = sum(len(events) for _, events in histories)
        assert 32768 <= total <= 262144
        if previous is not None:
            assert table == previous[0] and histories != previous[1]
        previous = pair
        saved.append(verify(label, table, histories))
        print('seed', seed, 'event bytes', total)

    verify(label, table, ())
    verify(label, table, tuple((s, b'') for s in range(49)))
    verify(label, table, tuple((s, bytes((code,)))
                               for code in range(36) for s in range(49)))
    assert verify(label, table, ((38, bytes((9, 6, 3))),))[0] == (11,)

    # A whole page of one-line entries leaves every nonempty fill possible.
    # Check cut propagation from many short endings after that prefix.
    for heights in product((1, 12, 24, 35), repeat=3):
        events = bytes(48) + bytes(h - 1 for h in heights)
        verify(label, table, tuple((s, events) for s in range(49)))

    # No adjacent pair in this tail exceeds a page, yet it fixes the result.
    tail = bytes((19, 19, 9, 4, 34))
    got, _ = verify(label, table, tuple((s, bytes(48) + tail) for s in range(49)))
    assert got == (35,) * 49
    verify(label, table, ((0, bytes(65536)), (1, bytes(65536)),
                          (48, bytes(range(36)) * 50), (0, b''), (0, b'')))
    for prior, expected in saved:
        assert prior == expected
    print('ok')


if __name__ == '__main__':
    main()
