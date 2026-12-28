"""Verify the histories, the quantizer definition and the complete ordered results."""

from workload import cases, special


def reference(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def check(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and len(actual) == len(histories)
    assert all(type(x) is int for x in actual)
    assert actual == expected
    return actual


def validate_table(table):
    assert type(table) is tuple and len(table) == 17
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 15 and max(row) < 15
        for carry, result in enumerate(row):
            total = carry + event
            if event == 16:
                expected = 7
            elif total >= 15:
                expected = total - 15
            else:
                expected = total
            assert result == expected
    assert [i for i, row in enumerate(table) if len(set(row)) == 1] == [16]


def generated(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
    label, = batch
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in " -" for c in label)
    payload = batch[label]
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    validate_table(table)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    resets = []
    tails = []
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        state, events = pair
        assert type(state) is int and 0 <= state < 15
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < len(table) for event in events)
        total += len(events)
        resets.append(events.count(16))
        if 16 in events:
            tails.append(len(events) - events.rindex(16) - 1)
    assert 32768 <= total <= 262144
    assert set(resets) == {0, 1, 2} and min(tails) >= 400
    print(seed, len(histories), "rows,", total, "events,", sum(resets),
          "restarts,", resets.count(0), "unbroken rows, shortest tail", min(tails))
    return label, table, histories, check(label, table, histories)


def edges(label, table):
    assert check(label, table, ()) == ()
    empty = tuple((x, b"") for x in range(15))
    assert check(label, table, empty) == tuple(range(15))
    for initial in range(15):
        check(label, table, tuple((initial, bytes([e])) for e in range(17)))
        for first in range(17):
            check(label, table, tuple((initial, bytes([first, e])) for e in range(17)))
    example = (12, bytes([6, 16, 13, 12]))
    assert check(label, table, (example,)) == (2,)
    long_row = bytes(range(16)) * 4096
    mixed = (example, (14, bytes([16, 16])), (0, long_row), (7, b""),
             (13, bytes([16]) + long_row[1:]), (3, long_row[:-1] + bytes([16])),
             (14, bytes([0, 15]) * 512), example)
    forward = check(label, table, mixed)
    assert check(label, table, mixed[::-1]) == forward[::-1]
    assert forward[1] == forward[5] == 7 and forward[6] == 14


def main():
    label, table, histories, saved = generated(1)
    other_label, other_table, other_histories, other_saved = generated(2)
    assert label == other_label and table == other_table and histories != other_histories
    edges(label, table)
    assert saved == reference(table, histories)
    assert other_saved == reference(other_table, other_histories)
    print("All checks passed.")


if __name__ == "__main__":
    main()
