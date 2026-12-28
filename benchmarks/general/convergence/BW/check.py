"""Verify complete answers against chronological, event-by-event accounting."""

from workload import cases, special


def reference(histories):
    answers = []
    for opening, events in histories:
        remaining = opening
        for event in events:
            if event:
                remaining -= min(remaining, event)
            else:
                remaining += min(50, 200 - remaining)
        answers.append(remaining)
    return tuple(answers)


def check(label, table, histories):
    expected = reference(histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    for (opening, events), answer in zip(histories, expected):
        state = opening
        for event in events:
            state = table[event][state]
        assert state == answer
    return actual, expected


def main():
    a, b = cases(1), cases(2)
    assert type(a) is type(b) is dict and len(a) == 1 and tuple(a) == tuple(b)
    label = next(iter(a))
    assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
    assert all(c.isalpha() or c == '-' for c in label)
    table, first = a[label]
    assert type(table) is tuple and len(table) == 33 and table == b[label][0]
    assert first != b[label][1]
    for column in table:
        assert type(column) is bytes and len(column) == 201
        assert max(column) < 201 and min(column) != max(column)

    saved = []
    for seed, data in ((1, a), (2, b)):
        assert data == cases(seed)
        assert type(data[label]) is tuple
        _, histories = data[label]
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        starts = set()
        total = 0
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            start, events = pair
            assert type(start) is int and 0 <= start <= 200
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < len(table) for e in events)
            total += len(events)
            starts.add(start)
        assert len(starts) == 96 and {0, 1, 2, 198, 199, 200} <= starts
        assert 32768 <= total <= 262144
        saved.append(check(label, table, histories))
        print(seed, len(histories), 'accounts,', total, 'events')

    check(label, table, ())
    for state in range(201):
        check(label, table, ((state, b''),) + tuple(
            (state, bytes([event])) for event in range(33)))

    logs = (b'', b'\0' * 5, b'\0\x20\x20\0\x10',
            bytes([1]) * 199, bytes([1]) * 200, bytes([1]) * 201,
            bytes([0, 32, 18]) * 71, bytes([32, 18, 0]) * 71,
            bytes([0, 32, 17]) * 16, bytes([32, 19, 0]) * 16,
            b'\0' + bytes([1]) * 200 + b'\0\0')
    check(label, table, ((200, b'\x20' * 65536),))
    for log in logs:
        batch = tuple((start, log) for start in (199, 0, 50, 200, 1, 149, 50))
        check(label, table, batch)
    for actual, expected in saved:
        assert actual == expected
    print('All single transitions, boundary histories and retained results passed')


if __name__ == '__main__':
    main()
