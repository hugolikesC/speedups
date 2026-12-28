"""Full chronological replay and edge checks for the ticket dispenser."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    answers = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def compare(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual


def sample(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    label, = data
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in ' -' for c in label)
    assert type(data[label]) is tuple
    table, histories = data[label]
    assert type(table) is tuple and len(table) == 5
    assert all(type(row) is bytes and len(row) == 200 and max(row) < 200
               for row in table)
    assert [e for e, row in enumerate(table) if len(set(row)) == 1] == [4]
    assert table[4] == bytes(200)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    resets = set()
    for pair in histories:
        assert type(pair) is tuple
        initial, events = pair
        assert type(initial) is int and 0 <= initial < 200
        assert type(events) is bytes and len(events) <= 65536
        assert all(code < 5 for code in events)
        total += len(events)
        resets.add(events.count(4))
        assert all(len(run) >= 379 for run in events.split(b'\x04'))
    assert 32768 <= total <= 262144
    assert 0 in resets and 1 in resets and 2 in resets
    return label, table, histories


def main():
    first = sample(1)
    second = sample(2)
    assert first[:2] == second[:2] and first[2] != second[2]
    saved = [compare(*first), compare(*second)]
    label, table, _ = first

    assert compare(label, table, ()) == ()
    empty = tuple((s, b'') for s in range(200))
    assert compare(label, table, empty) == tuple(range(200))
    singles = tuple((s, bytes((e,))) for e in range(5) for s in range(200))
    compare(label, table, singles)
    short = tuple((s, bytes(seq)) for s in (0, 89, 100, 199)
                  for seq in product(range(5), repeat=3))
    compare(label, table, short)

    example = ((89, bytes((1, 3, 2, 0))), (89, bytes((3, 1, 2, 0))),
               (199, bytes((0, 4, 4))), (0, bytes((3, 3, 3))),
               (104, bytes((3, 4, 3, 3, 1, 3))), (89, bytes((1, 3, 2, 0))))
    assert compare(label, table, example) == (111, 193, 0, 100, 120, 111)
    compare(label, table, ((199, bytes((2,)) * 1024),
                           (10, bytes((0, 3, 1, 3, 2)) * 512)))
    for job, old in zip((first, second), saved):
        assert compare(*job) == old
    print('ok')


if __name__ == '__main__':
    main()
