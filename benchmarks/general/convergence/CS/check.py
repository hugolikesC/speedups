"""Check exact states with chronological replay and boundary examples."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def verify(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def validate(seed):
    samples = cases(seed)
    assert type(samples) is dict and len(samples) == 1 and samples == cases(seed)
    label, = samples
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 80 and set(label).isdisjoint("[]|")
    pair = samples[label]
    assert type(pair) is tuple and len(pair) == 2
    table, histories = pair
    assert type(table) is tuple and len(table) == 4
    assert all(type(t) is bytes and len(t) == 161 and max(t) < 161 for t in table)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for h in histories:
        assert type(h) is tuple and len(h) == 2
        initial, events = h
        assert type(initial) is int and 0 <= initial < 161
        assert type(events) is bytes and len(events) <= 65536
        assert all(code < 4 for code in events)
    size = sum(len(events) for _, events in histories)
    assert 32768 <= size <= 262144
    print("seed", seed, "histories", len(histories), "events", size)
    return label, table, histories


def edges(label, table):
    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(161)))
    singles = tuple((s, bytes((event,))) for s in range(161) for event in range(4))
    actual, _ = verify(label, table, singles)
    rules = tuple(x for s in range(161) for x in
                  (s - 1 if s else 0, s - 4 if s >= 4 else 0, min(160, 120 + s), 120))
    assert actual == rules

    starts = (0, 1, 3, 4, 39, 40, 41, 119, 120, 159, 160)
    for n in range(2, 6):
        histories = tuple((s, bytes(word)) for word in product(range(4), repeat=n) for s in starts)
        verify(label, table, histories)

    # Exercise both clipping boundaries and carry that survives many months.
    for charge in (0, 79, 80, 81, 119, 120, 121, 159, 160, 161):
        month = bytes((2,)) + bytes(charge)
        verify(label, table, tuple((s, month * 12) for s in starts))
    example = (26, bytes((1, 0, 2, 1, 1)))
    mixed = (example, (160, bytes((3, 3))), (5, bytes(65536)),
             (0, bytes((2, 1, 2, 3, 2))), example)
    result, _ = verify(label, table, mixed)
    assert result == (133, 120, 0, 160, 133)


def main():
    label, table, a = validate(1)
    first, saved = verify(label, table, a)
    name, other, b = validate(2)
    assert name == label and other == table and b != a
    second, expected = verify(name, other, b)
    edges(label, table)
    assert special(label, table, b[::-1] + a) == expected[::-1] + saved
    assert first == saved and second == expected
    print("All checks passed.")


if __name__ == "__main__":
    main()
