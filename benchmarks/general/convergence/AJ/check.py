"""Compare complete state sequences against chronological table lookup."""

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
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def main():
    saved = []
    batches = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        label, = jobs
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(jobs[label]) is tuple
        table, histories = jobs[label]
        assert type(table) is tuple and len(table) == 2
        for transition in table:
            assert type(transition) is bytes and sorted(transition) == list(range(48))
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple
            start, events = pair
            assert type(start) is int and 0 <= start < 48
            assert type(events) is bytes and len(events) <= 65536
            assert all(event in (0, 1) for event in events)
        total = sum(len(events) for _, events in histories)
        assert 32768 <= total <= 262144
        saved.append(verify(label, table, histories))
        batches.append((label, table, histories))
        print("Seed", seed, "histories", len(histories), "events", total)

    assert batches[0][:2] == batches[1][:2] and batches[0][2] != batches[1][2]
    verify(label, table, ())
    for state in range(48):
        reverse, carrier = divmod(state, 24)
        step = -1 if reverse else 1
        assert table[0][state] == 24 * reverse + (carrier + step) % 24
        assert table[1][state] == 24 * (1 - reverse) + carrier

    for length in range(8):
        for word in product((0, 1), repeat=length):
            events = bytes(word)
            batch = tuple((state, events) for state in range(48))
            actual, _ = verify(label, table, batch)
            assert sorted(actual) == list(range(48))

    edges = ((0, b"\x00\x01"), (0, b"\x01\x00"), (47, b""),
             (24, b"\x00" * 49), (1, b"\x01" * 99), (0, b"\x00\x01"))
    assert verify(label, table, edges)[0] == (25, 47, 47, 47, 25, 25)
    assert all(actual == expected for actual, expected in saved)
    print("All state, order, type and saved-answer checks passed.")


if __name__ == "__main__":
    main()
