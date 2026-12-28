"""Check the domain rules and the complete sequence of returned positions."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    expected = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        expected.append(state)
    return tuple(expected)


def verify(label, table, histories):
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == replay(table, histories)
    return result


def main():
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        (label, job), = jobs.items()
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(job) is tuple and len(job) == 2
        table, histories = job
        assert type(table) is tuple and len(table) == 2
        for code, row in enumerate(table):
            assert type(row) is bytes and len(row) == 96
            assert sorted(row) == list(range(96))
            for state in range(96):
                assert row[state] == (state + (1 if code == 0 else -1)) % 96
        assert type(histories) is tuple and len(histories) == 64
        total = 0
        for entry in histories:
            assert type(entry) is tuple and len(entry) == 2
            initial, events = entry
            assert type(initial) is int and 0 <= initial < 96
            assert type(events) is bytes and 512 <= len(events) <= 1582
            assert set(events) <= {0, 1}
            total += len(events)
        assert 32768 <= total <= 262144
        if seed == 1:
            first_label, first_table, first_histories = label, table, histories
        else:
            assert (label, table) == (first_label, first_table)
            assert histories != first_histories
        saved.append((verify(label, table, histories), replay(table, histories)))
        print("seed", seed, "histories", len(histories), "events", total)

    assert verify(label, table, ()) == ()
    # Each starting state sees every binary word through length five.
    for state in range(96):
        histories = tuple((state, bytes(word)) for size in range(6)
                          for word in product((0, 1), repeat=size))
        verify(label, table, histories)
    assert verify(label, table, ((95, b"\x00"), (0, b"\x01"), (17, b""),
                                 (95, b"\x00"))) == (0, 95, 17, 0)
    verify(label, table, ((0, bytes(65536)), (95, b"\x01" * 65536),
                          (42, b"\x00\x01" * 32768)))
    for actual, expected in saved:
        assert actual == expected
    print("Transition, edge, exact type and saved answer checks passed.")


if __name__ == "__main__":
    main()
