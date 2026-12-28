"""Differential and structural checks for stock histories."""

from workload import cases, special


def chronological(table, histories):
    result = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def compare(label, table, histories):
    expected = chronological(table, histories)
    got = special(label, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected
    return got, expected


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1
        assert batch == cases(seed)
        label, payload = next(iter(batch.items()))
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and label.isprintable() and not set(label) & set("[]|")
        assert type(payload) is tuple
        table, histories = payload
        assert type(table) is tuple and len(table) == 8
        for row, change in zip(table, (-1, -2, -3, -4, 1, 12, 24, 36)):
            assert type(row) is bytes and len(row) == 121
            assert len(set(row)) > 1 and max(row) < 121
            for state in range(121):
                net = state - 24 + change
                assert row[state] == 24 + max(-24, min(net, 96))
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            initial, events = pair
            assert type(initial) is int and 0 <= initial < 121
            assert type(events) is bytes and len(events) <= 65536
            assert all(event < len(table) for event in events)
        total = sum(len(events) for _, events in histories)
        assert 32768 <= total <= 262144
        if previous:
            assert (label, table) == previous[:2] and histories != previous[2]
        previous = label, table, histories
        saved.append(compare(label, table, histories))
        print("seed", seed, "histories", len(histories), "events", total)

    assert compare(label, table, ())[0] == ()
    states = range(121)
    singles = tuple((s, bytes((e,))) for e in range(8) for s in states)
    saved.append(compare(label, table, singles))
    # No displacement, exact saturation, overshoot, and a partial recovery.
    for events in (b"", bytes((4, 0)) * 24, bytes([6]) * 5, bytes([3]) * 30,
                   bytes([7]) * 4 + bytes([2, 0]), bytes([3]) * 31 + bytes([5, 1]),
                   bytes((6, 3, 3, 3, 3, 3, 3)) * 12):
        saved.append(compare(label, table, tuple((s, events) for s in states)))
    long = bytes((0, 4)) * 32768
    assert compare(label, table, ((2, long), (80, long)))[0] == (2, 80)
    for got, expected in reversed(saved):
        assert got == expected
    print("ok")


if __name__ == "__main__":
    main()
