"""Check the printed grid, ordered table replay and retained answers."""

from workload import cases, special


def replay(table, histories):
    answers = []
    for initial, events in histories:
        cursor = initial
        for event in events:
            cursor = table[event][cursor]
        answers.append(cursor)
    return tuple(answers)


def verify(label, table, histories):
    expected = replay(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    return result, expected


def edges(label, table):
    verify(label, table, ())
    assert verify(label, table, tuple((s, b"") for s in range(216)))[0] == tuple(range(216))
    for count, row in enumerate(table):
        assert type(row) is bytes and len(row) == 216
        assert sorted(row) == list(range(216))
        # Independently count whole columns crossed from each starting line.
        for state, actual in enumerate(row):
            column, line = divmod(state, 54)
            crossed, line = divmod(line + count, 54)
            assert actual == 54 * ((column + crossed) % 4) + line
        one = bytes([count])
        verify(label, table, tuple((s, one) for s in range(216)))

    sample = ((52, bytes([3, 0, 53])), (215, b"\x01"), (12, b""),
              (215, b"\xff"), (52, bytes([3, 0, 53])))
    assert verify(label, table, sample)[0] == (108, 0, 12, 38, 108)
    shared = bytes(range(256))
    answers, _ = verify(label, table, tuple((s, shared) for s in range(216)))
    assert len(set(answers)) == 216


def main():
    saved = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
        label, payload = next(iter(batch.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(table) is tuple and len(table) == 256
        assert type(histories) is tuple and len(histories) == 24
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            state, events = pair
            assert type(state) is int and 0 <= state < 216
            assert type(events) is bytes and len(events) <= 65536
        volume = sum(len(events) for _, events in histories)
        assert 32768 <= volume <= 262144
        saved.append(verify(label, table, histories))
        if seed == 1:
            first_label, first_table, first_histories = label, table, histories
            edges(label, table)
        else:
            assert label == first_label and table == first_table
            assert histories != first_histories
        print(seed, len(histories), volume)
    assert all(actual == expected for actual, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
