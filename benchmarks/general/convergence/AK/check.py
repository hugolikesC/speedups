"""Check ticket states against chronological table lookup."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    out = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        out.append(state)
    return tuple(out)


def verify(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def check_table(table):
    assert type(table) is tuple and len(table) == 4
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 48
        assert sorted(row) == list(range(48))
        for state, nxt in enumerate(row):
            if event == 3:
                assert nxt // 2 == state // 2 and nxt % 2 != state % 2
            else:
                sign = 1 if state % 2 == 0 else -1
                delta = (1, 2, -1)[event] * sign
                assert (nxt - state) % 48 == (2 * delta) % 48


def main():
    saved = []
    jobs = []
    for seed in (1, 2):
        job = cases(seed)
        assert type(job) is dict and len(job) == 1 and job == cases(seed)
        label, = job
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 1 <= len(label) <= 80 and set(label).isdisjoint("[]|")
        assert type(job[label]) is tuple
        table, histories = job[label]
        check_table(table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            state, events = pair
            assert type(state) is int and 0 <= state < 48
            assert type(events) is bytes and len(events) <= 65536
            assert all(event < len(table) for event in events)
        total = sum(len(events) for _, events in histories)
        assert 32768 <= total <= 262144
        saved.append(verify(label, table, histories))
        saved.append(verify(label, table, histories[::-1]))
        jobs.append((label, table, histories))
        print(seed, len(histories), total)
    assert jobs[0][:2] == jobs[1][:2] and jobs[0][2] != jobs[1][2]

    saved.append(verify(label, table, ()))
    for length in range(5):
        for word in product(range(4), repeat=length):
            events = bytes(word)
            batch = tuple((state, events) for state in range(48))
            actual, expected = verify(label, table, batch)
            assert len(set(actual)) == 48
            saved.append((actual, expected))

    edge = ((46, bytes((0, 1, 2, 3, 0))), (1, b"\x03" * 65536),
            (47, b""), (0, b"\x02"), (0, b"\x03\x00"),
            (0, b"\x00\x03"), (47, b""), (5, b"\x02\x03\x03\x03"))
    answers, expected = verify(label, table, edge)
    assert answers[:7] == (1, 1, 47, 46, 47, 3, 47)
    saved.append((answers, expected))
    for actual, expected in saved:
        assert actual == expected
    print("OK")


if __name__ == "__main__":
    main()
