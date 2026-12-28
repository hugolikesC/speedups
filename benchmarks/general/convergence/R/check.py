"""Compare against ordinary forward replay of each supplied transition."""

from workload import cases, special


def replay(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def exact(actual, expected):
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected


def compare(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    exact(actual, expected)
    return actual, expected


def validate(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    label, pair = next(iter(jobs.items()))
    assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(pair) is tuple and len(pair) == 2
    table, histories = pair
    assert type(table) is tuple and len(table) == 32
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 256 and len(set(row)) > 1
        for alpha, value in enumerate(row):
            raw = alpha + event + 1 if event < 16 else alpha - (event - 15)
            assert value == (0 if raw < 0 else 255 if raw > 255 else raw)
    assert type(histories) is tuple and len(histories) == 64
    size = 0
    for history in histories:
        assert type(history) is tuple and len(history) == 2
        alpha, events = history
        assert type(alpha) is int and 0 <= alpha < 256
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < len(table) for event in events)
        size += len(events)
    assert 32768 <= size <= 262144
    print("Seed", seed, "has", size, "events across", len(histories), "pixels")
    return label, table, histories


def edges(label, table):
    compare(label, table, ())
    compare(label, table, tuple((x, b"") for x in range(256)))
    for event in range(32):
        compare(label, table, tuple((x, bytes([event])) for x in range(256)))
    for x in (0, 1, 127, 254, 255):
        compare(label, table, tuple((x, bytes([a, b])) for a in range(32)
                                    for b in range(32)))

    example = ((250, bytes([15, 23])), (250, bytes([23, 15])))
    exact(special(label, table, example), (247, 255))
    for event in (15, 31):
        full = bytes([event])
        smaller = bytes([event - 1])
        opposite = bytes([event ^ 16])
        for n in (14, 15, 16):
            tail = full * n + smaller + opposite * 3
            compare(label, table, tuple((x, tail) for x in range(256)))
    balanced = bytes([0, 16]) * 32768
    compare(label, table, ((0, balanced), (255, balanced), (127, balanced)))


def main():
    label, table, first = validate(1)
    saved, expected = compare(label, table, first)
    other_label, other_table, second = validate(2)
    assert label == other_label and table == other_table and first != second
    compare(label, table, second)
    compare(label, table, second[::-1] + first[::2])
    edges(label, table)
    exact(saved, expected)
    exact(special(label, table, first), expected)
    print("Forward replay, exact types, boundary cases and saved replies passed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
