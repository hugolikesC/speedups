"""Check the transition table, its domain meaning and the final status reader."""

from workload import cases, special


def replay(table, initial, events):
    state = initial
    for code in events:
        state = table[code][state]
    return state


def report(initial, events):
    # Independent model using one base-four digit per chute.
    lanes = []
    for _ in range(4):
        initial, digit = divmod(initial, 4)
        lanes.append(digit)
    for event in events:
        if event == 16:
            lanes = [0, 0, 0, 0]
        else:
            chute, status = divmod(event, 4)
            lanes[chute] = status
    state = 0
    for digit in reversed(lanes):
        state = 4 * state + digit
    return state


def verify(label, table, histories):
    expected = tuple(replay(table, i, e) for i, e in histories)
    assert expected == tuple(report(i, e) for i, e in histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple
    assert all(type(x) is int for x in actual)
    assert actual == expected, (actual, expected)
    return actual, expected


def generated(seed):
    payloads = cases(seed)
    assert type(payloads) is dict and len(payloads) == 1
    assert payloads == cases(seed)
    label, payload = next(iter(payloads.items()))
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 80 and not set("[]|") & set(label)
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    assert type(table) is tuple and len(table) == 17
    assert all(type(row) is bytes and len(row) == 256 for row in table)
    assert [i for i, row in enumerate(table) if len(set(row)) == 1] == [16]
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    size = 0
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, events = pair
        assert type(initial) is int and 0 <= initial < 256
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < len(table) for event in events)
        size += len(events)
    assert 32768 <= size <= 262144
    return label, table, histories


def main():
    a, t, first = generated(1)
    b, u, second = generated(2)
    assert (a, t) == (b, u) and first != second
    saved = [verify(a, t, first), verify(b, u, second)]
    verify(a, t, ())
    verify(a, t, first[::-1])

    # Every initial state with no events and with each single event.
    for base in (0, 128):
        for seq in (b"", *(bytes([event]) for event in range(17))):
            verify(a, t, tuple((i, seq) for i in range(base, base + 128)))

    # Unreported chutes, a clear between updates, repeated clears, and
    # a repeated report on just one chute that leaves the others untouched.
    edge = ((54, bytes([0, 6, 13, 7])), (255, bytes([6, 16, 13, 2, 12])),
            (99, bytes([16, 16])), (255, bytes([0]) * 399),
            (0, bytes([3, 7, 11, 15])), (255, bytes([0, 4, 8, 12])))
    assert verify(a, t, edge)[0] == (124, 2, 0, 252, 255, 0)
    for event in range(17):
        verify(a, t, tuple((initial, bytes([event, later]))
                           for initial in (0, 37, 228, 255) for later in range(17)))
    assert all(result == expected for result, expected in saved)
    print("OK  two seeds, 4352 single transitions, empty histories, ordered pairs and saved replies")


if __name__ == "__main__":
    main()
