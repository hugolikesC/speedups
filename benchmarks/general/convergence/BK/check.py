"""Differential checks for the routing history workload."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def compare(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(v) is int for v in actual)
    assert actual == expected
    return actual, expected


def validate_table(table):
    assert type(table) is tuple and len(table) == 4
    for row in table:
        assert type(row) is bytes and len(row) == 120 and max(row) < 120
    assert [i for i, row in enumerate(table) if len(set(row)) == 1] == [3]
    # Check the wrap of each slot independently of the table constructor.
    for s in range(120):
        assert table[0][s] == s + (1 if s % 8 != 7 else -7)
        assert table[1][s] == s + (8 if s % 40 < 32 else -32)
        assert table[2][s] == s + (40 if s < 80 else -80)
        assert table[3][s] == 0


def main():
    retained = []
    first = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and cases(seed) == jobs
        label, job = next(iter(jobs.items()))
        assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
        assert all(c.isalpha() or c in ' -' for c in label)
        assert type(job) is tuple and len(job) == 2
        table, histories = job
        validate_table(table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = 0
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            state, events = pair
            assert type(state) is int and 0 <= state < 120
            assert type(events) is bytes and len(events) <= 65536
            assert all(event < len(table) for event in events)
            total += len(events)
        assert 32768 <= total <= 262144
        if first is None:
            first = label, table, histories
        else:
            assert first[:2] == (label, table) and first[2] != histories
        retained.append(compare(label, table, histories))
        compare(label, table, histories[::-1])
        print(seed, len(histories), 'histories', total, 'events',
              sum(e.count(3) for _, e in histories), 'handovers',
              sum(3 not in e for _, e in histories), 'without handover')

    compare(label, table, ())
    # Every initial state, including empty histories and all single transitions.
    for length in range(4):
        for codes in product(range(4), repeat=length):
            compare(label, table, tuple((s, bytes(codes)) for s in range(120)))

    edges = ((119, b''), (119, bytes([0, 2, 3, 1, 1, 0])),
             (109, bytes([3, 3, 2])), (7, bytes([2, 1, 0, 3])),
             (109, bytes([3, 3, 2])))
    got, _ = compare(label, table, edges)
    assert got == (119, 17, 40, 0, 40)
    long = bytes([2, 0, 1, 0]) * 16384
    compare(label, table, ((37, long), (7, bytes([3]) + long[1:]), (88, long[:-1] + bytes([3]))))
    assert all(answer == expected for answer, expected in retained)
    print('All checks passed.')


if __name__ == '__main__':
    main()
