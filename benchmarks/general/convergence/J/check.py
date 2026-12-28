"""Contract, meter semantics and differential checks. Run with python3 -B check.py."""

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
    assert type(actual) is tuple and all(type(s) is int for s in actual)
    assert actual == expected
    return actual, expected


def check_table(label, table):
    # Number positions by enumeration, independent of the packing formula.
    displays = [()] + [(lo, hi) for hi in range(21) for lo in range(hi + 1)]
    assert type(table) is tuple and len(table) == 22
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == len(displays) == 232
        assert max(row) < len(displays)
        for state, prior in enumerate(displays):
            values = prior + (code,)
            expected = () if code == 21 else (min(values), max(values))
            assert displays[row[state]] == expected
        histories = tuple((s, bytes([code])) for s in range(len(displays)))
        verify(label, table, histories)
    assert [i for i, row in enumerate(table) if len(set(row)) == 1] == [21]


def check_edges(label, table):
    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(232)))
    examples = (
        (0, bytes([14, 21, 5, 3, 4])),
        (19, b""),
        (231, bytes([21, 21, 0])),
        (1, bytes([20, 21])),
        (0, bytes([20])),
    )
    assert verify(label, table, examples)[0] == (19, 19, 1, 0, 231)

    # Both sides of the short-tail branch, including consecutive clears.
    for size in (0, 1, 7, 8, 9, 10, 31):
        tail = (bytes([7, 4, 12]) * 11)[:size]
        for prefix in (b"", bytes([21]), bytes([0, 20, 21, 3, 21, 21])):
            verify(label, table, tuple((s, prefix + tail) for s in range(232)))

    # Every prior display and every pair of observed extrema on the long path.
    for hi in range(21):
        for lo in range(hi + 1):
            events = bytes([hi, (hi + lo) // 2, lo]) * 4
            verify(label, table, tuple((s, events) for s in range(232)))

    verify(label, table, (
        (231, bytes(65536)),
        (19, bytes([21]) * 65536),
        (0, bytes([11]) * 65535 + bytes([20])),
        (1, bytes([0, 21]) + bytes([9]) * 65534),
    ))


def main():
    if not __debug__:
        raise RuntimeError("Run checks with assertions enabled")
    saved = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        (label, payload), = data.items()
        assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        if seed == 1:
            check_table(label, table)
            first = label, table, histories
        else:
            assert (label, table) == first[:2] and histories != first[2]
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = affected = clears = 0
        for item in histories:
            assert type(item) is tuple and len(item) == 2
            initial, events = item
            assert type(initial) is int and 0 <= initial < 232
            assert type(events) is bytes and len(events) <= 65536
            assert all(code < 22 for code in events)
            total += len(events)
            affected += 21 in events
            clears += events.count(21)
        assert 32768 <= total <= 262144 and 0 < affected < len(histories)
        saved.append(verify(label, table, histories))
        verify(label, table, histories[::-1])
        print(f"Seed {seed}, {len(histories)} histories, {total} events, "
              f"{clears} clears in {affected} histories")
    check_edges(label, table)
    for actual, expected in saved:
        assert actual == expected
    print("All checks passed")


if __name__ == "__main__":
    main()
