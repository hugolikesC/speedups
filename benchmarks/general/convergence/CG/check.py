"""Check the workflow rules and compare with complete chronological replay."""

from itertools import product

from workload import cases, special


def by_rule(state, event):
    queue, status = divmod(state, 10)
    paused, phase = divmod(status, 5)
    if event == 0:
        phase = 1
    elif event == 1 and phase == 1:
        phase = 2
    elif event == 2 and phase == 2:
        phase = 1
    elif event == 3 and phase in (1, 2):
        phase = 3
    elif event == 4 and phase == 3:
        phase = 1
    elif event == 5 and phase == 2:
        phase = 4
    elif event == 6 and phase == 4:
        phase = 0
    elif event == 7 and phase in (1, 2, 3):
        phase = 0
    elif event in (8, 9):
        paused = int(event == 8)
    elif event >= 10:
        queue = event - 10
    return 10 * queue + 5 * paused + phase


def replay(table, histories):
    result = []
    for state, actions in histories:
        for action in actions:
            state = table[action][state]
        result.append(state)
    return tuple(result)


def check(label, table, histories):
    expected = replay(table, histories)
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected
    return answer, expected


def generated(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1
    label, payload = next(iter(batch.items()))
    assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    assert type(table) is tuple and len(table) == 13
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 30 and max(row) < 30
        assert row == bytes(by_rule(s, event) for s in range(30))
        assert len(set(row)) > 1
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for history in histories:
        assert type(history) is tuple and len(history) == 2
        start, actions = history
        assert type(start) is int and 0 <= start < 30
        assert type(actions) is bytes and len(actions) <= 65536
        assert all(action < len(table) for action in actions)
        total += len(actions)
    assert 32768 <= total <= 262144
    assert batch == cases(seed)
    print("Seed", seed, len(histories), "histories", total, "events")
    return label, table, histories


def main():
    first = generated(1)
    second = generated(2)
    label, table, histories = first
    assert first[:2] == second[:2] and histories != second[2]
    saved = [check(*first), check(*second), check(label, table, histories[::-1])]
    check(label, table, ())
    for length in (0, 1, 2):
        for actions in product(range(13), repeat=length):
            check(label, table, tuple((x, bytes(actions)) for x in range(30)))

    # Settings on both sides of a selection, missing settings, no selection,
    # canceled drafts, interleaved repeats and a long unattended interval.
    streams = (
        (12, 8, 0, 1, 5), (9, 8, 11, 10, 0, 12, 9, 1, 3, 4),
        (5, 6, 8, 0, 0), (12, 11, 0), (1, 2, 3, 4, 7),
        (0, 1, 2, 9, 0, 1, 5, 6), (0, 1, 5, 7), (8, 12, 0),
    )
    for actions in streams:
        check(label, table, tuple((x, bytes(actions)) for x in range(30)))
    assert special(label, table, ((0, bytes(streams[0])),)) == (29,)
    check(label, table, ((17, bytes((1, 2)) * 32768), (0, b""), (2, bytes(65536))))
    for actual, expected in saved:
        assert actual == expected
    print("All checks passed.")


if __name__ == "__main__":
    main()
