"""Compare every result with chronological transition-table replay."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def verify(label, table, histories):
    expected = reference(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    return result


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1
        label, payload = next(iter(jobs.items()))
        assert type(label) is str and 0 < len(label) <= 80
        assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(table) is tuple and len(table) == 9
        for used, row in enumerate(table):
            assert type(row) is bytes and len(row) == 49 and max(row) < 49
            assert len(set(row)) > 1
            for state, successor in enumerate(row):
                raw = state + 2 - used
                assert successor == (0 if raw < 0 else 48 if raw > 48 else raw)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            initial, events = pair
            assert type(initial) is int and 0 <= initial < 49
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 9 for e in events)
        total = sum(len(events) for _, events in histories)
        assert 32768 <= total <= 262144
        if previous is not None:
            assert previous[:2] == (label, table)
            assert previous[2] != histories
        previous = label, table, histories
        answer = verify(label, table, histories)
        saved.append((answer, reference(table, histories)))
        assert cases(seed) == jobs
        print(seed, len(histories), total)

    assert verify(label, table, ()) == ()
    states = range(49)
    for size in range(4):
        for events in product(range(9), repeat=size):
            verify(label, table, tuple((s, bytes(events)) for s in states))

    # Exact saturation, overshoot, recovery, no drift and long neutral runs.
    patterns = (bytes(24), bytes(23) + bytes([1]), bytes([8]) * 8,
                bytes([7]) * 10 + bytes([0, 1]), bytes([0, 4]) * 500,
                bytes([2]) * 1024, bytes([8]) * 8 + bytes(2),
                bytes([8, 1, 2, 0]) * 16, bytes([0]) * 40 + bytes([7]) * 4)
    for events in patterns:
        verify(label, table, tuple((s, events) for s in states))
    mixed = ((48, bytes([8]) * 8 + bytes(2)), (3, b""), (3, bytes([7, 0, 1])),
             (0, bytes(24)), (3, b""))
    assert verify(label, table, mixed) == (4, 3, 3, 48, 3)
    assert all(actual == expected for actual, expected in saved)
    print("ok")


if __name__ == "__main__":
    main()
