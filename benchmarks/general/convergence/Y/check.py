"""Differential checks against chronological table replay."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def verify(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (histories, expected, actual)
    return actual, expected


def validate(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    (label, payload), = data.items()
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    assert type(table) is tuple and len(table) == 7
    for row in table:
        assert type(row) is bytes and len(row) == 12 and max(row) < 12
        assert len(set(row)) > 1
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for job in histories:
        assert type(job) is tuple and len(job) == 2
        initial, events = job
        assert type(initial) is int and 0 <= initial < 12
        assert type(events) is bytes and len(events) <= 65536
        assert max(events, default=0) < 7
        total += len(events)
    assert 32768 <= total <= 262144
    print("seed", seed, "histories", len(histories), "events", total)
    return label, table, histories


def main():
    label, table, first = validate(1)
    second_label, second_table, second = validate(2)
    assert (label, table) == (second_label, second_table) and first != second
    saved = [verify(label, table, batch) for batch in (first, second, ())]
    for length in range(4):
        for pattern in product(range(7), repeat=length):
            verify(label, table, tuple((s, bytes(pattern)) for s in range(12)))

    for events in (bytes((4, 1, 1, 1, 1, 1, 2, 2)),
                   bytes((3, 6, 6, 6, 6, 6, 5)),
                   bytes((3, 3, 1, 6, 4, 4, 5, 1, 3, 5)),
                   bytes((1, 3, 2, 5, 4, 2)), bytes(256)):
        verify(label, table, tuple((s, events) for s in range(12)))
    converging = bytes((4, 1, 1, 1, 1, 1))
    jobs = tuple((s, converging) for s in range(12))
    assert verify(label, table, jobs)[0] == (5,) * 12
    assert verify(label, table, ((2, bytes((1, 3, 2, 5, 4, 2))),))[0] == (3,)
    long_pair = bytes((1, 2)) * 32768
    assert verify(label, table, ((0, long_pair), (4, long_pair)))[0] == (0, 4)
    assert all(answer == expected for answer, expected in saved)
    assert special(label, table, first) == saved[0][0]
    print("passed generated histories, short sequences, boundary cases and saved answers")


if __name__ == "__main__":
    main()
