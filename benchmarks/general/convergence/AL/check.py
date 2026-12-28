"""Replay with python3 -B check.py."""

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


def verify(label, table, histories):
    expected = reference(table, histories)
    got = special(label, table, histories)
    assert type(got) is tuple and all(type(v) is int for v in got)
    assert got == expected
    return got, expected


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        job = cases(seed)
        assert type(job) is dict and len(job) == 1 and job == cases(seed)
        label, = job
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 1 <= len(label) <= 80 and type(job[label]) is tuple
        table, histories = job[label]
        if previous:
            assert previous[:2] == (label, table) and previous[2] != histories
        previous = label, table, histories
        assert type(table) is tuple and len(table) == 2
        for event, row in enumerate(table):
            assert type(row) is bytes and len(row) == 100
            assert sorted(row) == list(range(100))
            for state in range(100):
                assert row[state] == (state + (1 if event == 0 else -1)) % 100
        assert type(histories) is tuple and len(histories) == 80
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            start, events = pair
            assert type(start) is int and 0 <= start < 100
            assert type(events) is bytes and 510 <= len(events) <= 850
            assert max(events) <= 1
        total = sum(len(e) for _, e in histories)
        assert 32768 <= total <= 262144
        saved.append(verify(label, table, histories))
        print("PASS seed", seed, len(histories), "histories", total, "events")

    assert verify(label, table, ())[0] == ()
    for n in range(6):
        for word in product((0, 1), repeat=n):
            events = bytes(word)
            batch = tuple((s, events) for s in range(100))
            result, expected = verify(label, table, batch)
            assert len(set(result)) == 100
            saved.append((result, expected))
    example = ((99, bytes((0, 0, 1, 0))), (0, b"\x01"), (31, b""),
               (11, b"\x01" * 1300), (99, b"\x00" * 205), (31, b""))
    assert verify(label, table, example)[0] == (1, 99, 31, 11, 4, 31)
    assert all(got == expected for got, expected in saved)
    print("PASS empty batch, all short words from every state, wraparound and saved replies")


if __name__ == "__main__":
    main()
