"""Replay full logs and verify the counter rules independently."""

from itertools import product

from workload import cases, special


def step(state, button):
    out, scan = divmod(state, 3)
    if button == 0:
        if scan == 1 and out < 72:
            out += 1
        if scan == 2 and out > 0:
            out -= 1
    return 3 * out + (button if button in (1, 2) else 0)


def replay(table, histories):
    answers = []
    for state, events in histories:
        for button in events:
            state = table[button][state]
        answers.append(state)
    return tuple(answers)


def compare(label, table, histories):
    expected = replay(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(s) is int for s in result)
    assert result == expected
    return result, expected


def edges(label, table):
    states = range(3 * (72 + 1))
    assert type(table) is tuple and len(table) == 4
    for button, row in enumerate(table):
        assert type(row) is bytes and len(row) == len(states) and max(row) in states
        assert all(value == step(state, button) for state, value in enumerate(row))
    compare(label, table, ())
    compare(label, table, tuple((s, b"") for s in states))
    compare(label, table, tuple((s, bytes((a,))) for s in states for a in range(4)))

    # Exercise the bulk path for every initial state, including carry-in and
    # over-capacity scans. An extra confirmation cannot commit the same scan twice.
    runs = (
        bytes([0]) * 16, bytes([1, 0]) * 100, bytes([2, 0]) * 100,
        bytes([0, 2, 0, 1, 0, 2, 3, 0]) * 8,
        bytes([1, 0, 2, 0]) * 100, bytes([2, 1, 0, 0, 2, 0, 3, 1]) * 8,
        bytes([1, 0]) * 89 + bytes([2, 0]) * 90 + bytes([2]),
        bytes([0, 3, 2, 1, 3, 1, 0, 2]) * 2,
    )
    compare(label, table, tuple((s, run) for s in states for run in runs))

    # A suffix of voids preserves the balance. Put the test words at either
    # end to check both pending scans and incomplete final moves.
    words = tuple(bytes(x) for x in product(range(4), repeat=5))
    padding = bytes([3]) * 11
    for s in (0, 1, 2, 106, 107, 215, 216, 217, 218):
        compare(label, table, tuple((s, w + padding) for w in words))
        compare(label, table, tuple((s, padding + w) for w in words))


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        sample = cases(seed)
        assert type(sample) is dict and len(sample) == 1 and sample == cases(seed)
        label, = sample
        assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
        assert all(c.isalpha() or c in " -" for c in label)
        payload = sample[label]
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for history in histories:
            assert type(history) is tuple and len(history) == 2
            state, events = history
            assert type(state) is int and 0 <= state < len(table[0])
            assert type(events) is bytes and len(events) <= 65536
            assert max(events, default=0) < len(table)
        total = sum(len(log) for _, log in histories)
        assert 32768 <= total <= 262144
        if previous is None:
            edges(label, table)
        else:
            assert (label, table) == previous[:2] and histories != previous[2]
        saved.append(compare(label, table, histories))
        compare(label, table, histories[::-1])
        previous = label, table, histories
        print(seed, len(histories), "histories,", total, "event bytes")
    assert all(got == expected for got, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
