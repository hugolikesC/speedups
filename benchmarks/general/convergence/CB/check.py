"""Offline checks of the packing log model and first-principles replay."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def check_rules(table):
    assert type(table) is tuple and len(table) == 7
    for row in table:
        assert type(row) is bytes and len(row) == 39 and max(row) < 39
        assert len(set(row)) > 1
    for state in range(39):
        mode, count = divmod(state, 13)
        expected = (
            count, 13 + count, 26 + count,
            state + int(mode == 0 and count < 12),
            state + int(mode == 1 and count < 12),
            state - int(mode == 1 and count > 0),
            state - count,
        )
        assert tuple(row[state] for row in table) == expected


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        (label, pair), = jobs.items()
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and all(ch.isalpha() or ch in " -" for ch in label)
        assert type(pair) is tuple and len(pair) == 2
        table, histories = pair
        check_rules(table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = 0
        for history in histories:
            assert type(history) is tuple and len(history) == 2
            initial, events = history
            assert type(initial) is int and 0 <= initial < 39
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 7 for e in events)
            total += len(events)
        assert 32768 <= total <= 262144
        if previous:
            assert previous[:2] == (label, table) and histories != previous[2]
        previous = label, table, histories
        saved.append(verify(label, table, histories))
        print(seed, len(histories), "histories,", total, "event bytes")

    verify(label, table, ())
    for n in range(4):
        for codes in product(range(7), repeat=n):
            events = bytes(codes)
            verify(label, table, tuple((s, events) for s in range(39)))

    edges = ((38, b""), (0, bytes([3]) * 25), (13, bytes([5]) * 20),
             (25, bytes([6, 4, 3])), (11, bytes([1, 5, 2, 3, 6, 3, 0, 3])),
             (1, bytes([0, 1, 2, 3, 6, 4])), (25, bytes([6, 4, 3])))
    assert verify(label, table, edges)[0] == (38, 12, 13, 14, 1, 26, 14)
    for actual, expected in saved:
        assert actual == expected
    print("All checks passed.")


if __name__ == "__main__":
    main()
