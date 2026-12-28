"""Check both the transition table and final cursors against a layout model."""

import workload


def _layout(initial, events):
    # Track an absolute column number and free space instead of a cursor code.
    col, filled = divmod(initial, 57)
    free = 56 - filled
    for event in events:
        if event == 6:
            col = 2 * (col // 2 + 1)
            free = 56
        elif event == 5:
            col += 1
            free = 56
        else:
            height = (1, 2, 4, 6, 12)[event]
            if event and free < 56:
                free -= 1
            if free < height:
                col += 1
                free = 56
            free -= height
    return 57 * (col % 2) + (56 - free)


def _compare(label, table, histories):
    expected = []
    for start, events in histories:
        state = start
        for event in events:
            state = table[event][state]
        assert state == _layout(start, events)
        expected.append(state)
    answers = workload.special(label, table, histories)
    assert type(answers) is tuple and all(type(v) is int for v in answers)
    assert answers == tuple(expected)
    return answers, tuple(expected)


def _validate(jobs):
    assert type(jobs) is dict and len(jobs) == 1
    label, payload = next(iter(jobs.items()))
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert label.isprintable() and all(c.isalpha() or c in " -" for c in label)
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    assert type(table) is tuple and len(table) == 7
    for row in table:
        assert type(row) is bytes and len(row) == 114 and max(row) < 114
    assert [i for i, row in enumerate(table) if len(set(row)) == 1] == [6]
    assert type(histories) is tuple and len(histories) == 64
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, events = pair
        assert type(initial) is int and 0 <= initial < 114
        assert type(events) is bytes and len(events) <= 65536
        assert all(e < 7 for e in events)
    total = sum(len(e) for _, e in histories)
    assert 32768 <= total <= 262144
    assert sum(len(e) <= 15 for _, e in histories) == 48
    assert sum(len(e) >= 11520 for _, e in histories) == 3
    return label, table, histories


def main():
    saved = []
    generated = []
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert jobs == workload.cases(seed)
        label, table, histories = _validate(jobs)
        generated.append((label, table, histories))
        saved.append(_compare(label, table, histories))
        print(seed, len(histories), sum(len(e) for _, e in histories))
    assert generated[0][:2] == generated[1][:2]
    assert generated[0][2] != generated[1][2]

    _compare(label, table, ())
    for state in range(114):
        paths = [b""] + [bytes([a]) for a in range(7)]
        paths += [bytes([a, b]) for a in range(7) for b in range(7)]
        _compare(label, table, tuple((state, p) for p in paths))

    edges = ((53, bytes([1])), (54, bytes([1])), (113, bytes([0])),
             (53, bytes([1, 0, 5, 4])), (57, bytes([5, 6, 6])),
             (0, bytes(65536)), (113, bytes([6]) + bytes(112)),
             (1, bytes([0, 6, 2, 4, 6, 5])), (113, b""))
    answers, _ = _compare(label, table, edges)
    assert answers[:5] == (56, 59, 1, 12, 0)
    assert answers[-3:] == (113, 57, 113)
    assert all(old == expected for old, expected in saved)
    print("ok")


if __name__ == "__main__":
    main()
