"""Run with python3 -B check.py in this directory."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    answers = []
    for state, events in histories:
        for code in events:
            state = table[code][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    expected = replay(table, histories)
    result = special(label, table, histories)
    if (type(result) is not tuple or result != expected or
            any(type(x) is not int for x in result)):
        raise AssertionError("final states, order or types differ")
    return result, expected


def edges(label, table):
    # Independent one-step expectations in state order 0 through 7.
    assert table == (
        bytes((1, 1, 1, 1, 5, 5, 5, 5)),
        bytes((0, 0, 2, 2, 4, 4, 6, 6)),
        bytes((2, 3, 2, 3, 6, 7, 6, 7)),
        bytes((0, 1, 0, 1, 4, 5, 4, 5)),
        bytes((4, 5, 6, 7, 4, 5, 6, 7)),
        bytes((0, 1, 2, 3, 0, 1, 2, 3)),
        bytes(8),
    )
    verify(label, table, ())
    for length in range(4):
        for state in range(8):
            verify(label, table, tuple((state, bytes(seq))
                                       for seq in product(range(7), repeat=length)))

    logs = (
        (7, bytes((3, 1, 6, 6, 2, 0, 4, 1))),
        (5, bytes((2, 0, 1)) * 1000),
        (6, bytes((2, 3, 4, 5)) * 250 + bytes((0, 6))),
        (7, bytes((6, 0, 1, 2)) + bytes((4, 5)) * 1000),
        (7, b""),
        (7, bytes((3, 1, 6, 6, 2, 0, 4, 1))),
    )
    got, _ = verify(label, table, logs)
    assert got == (4, 4, 0, 2, 7, 4)


def main():
    saved = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
        label, payload = next(iter(batch.items()))
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(table) is tuple and len(table) == 7
        assert all(type(col) is bytes and len(col) == 8 and max(col) < 8
                   for col in table)
        assert [i for i, col in enumerate(table) if len(set(col)) == 1] == [6]
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = resets = 0
        gaps = []
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            start, events = pair
            assert type(start) is int and 0 <= start < 8
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 7 for e in events)
            total += len(events)
            positions = [i for i, e in enumerate(events) if e == 6]
            resets += len(positions)
            gaps.extend(b - a for a, b in zip(positions, positions[1:]))
        assert 32768 <= total <= 262144 and gaps and min(gaps) >= 240
        if seed == 1:
            first = label, table, histories
            edges(label, table)
        else:
            assert (label, table) == first[:2] and histories != first[2]
        saved.append(verify(label, table, histories))
        print(seed, len(histories), "histories", total, "events", resets,
              "depot returns, minimum separation", min(gaps))
    for result, expected in saved:
        assert result == expected
    print("All checks passed.")


if __name__ == "__main__":
    main()
