"""Check every transition, chronological replay and saved answers."""

from workload import cases, special


def expected_step(event, state):
    lane = state % 8
    offset = state - lane
    if event < 3:
        return (state + (8, 32, -8)[event]) % 256
    if event == 3:
        return lane
    if event == 4:
        return offset + (7, 6, 5, 4, 3, 2, 1, 0)[lane]
    if event == 5:
        return offset + (0, 2, 4, 6, 1, 3, 5, 7)[lane]
    if event < 14:
        if event == 6 + lane:
            return state + (1 if lane % 2 == 0 else -1)
        return state
    return offset + event - 14


def replay(table, histories):
    results = []
    for initial, events in histories:
        current = initial
        for e in events:
            current = table[e][current]
        results.append(current)
    return tuple(results)


def verify(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def edges(label, table):
    verify(label, table, ())
    for state in range(256):
        singles = tuple((state, bytes((e,))) for e in range(len(table)))
        got, _ = verify(label, table, ((state, b""),) + singles)
        assert got[0] == state
        assert got[1:] == tuple(expected_step(e, state) for e in range(len(table)))

    for a in range(len(table)):
        for start in (0, 7, 248, 255):
            verify(label, table, tuple((start, bytes((a, b))) for b in range(len(table))))

    sample = (242, bytes((1, 4, 3, 2, 11, 0, 0)))
    cases_to_check = (
        sample, (255, b""), (0, bytes((2,)) * 65_535),
        (71, bytes((4, 5, 14, 6)) * 32),
        (0, bytes((0, 1, 3, 2, 21, 3, 0, 4)) * 64),
        (137, bytes((1, 2, 0, 3)) * 16_384), sample,
    )
    got, _ = verify(label, table, cases_to_check)
    assert got[0] == got[-1] == 12


def check():
    saved = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and cases(seed) == data
        (label, job), = data.items()
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(job) is tuple and len(job) == 2
        table, histories = job
        assert type(table) is tuple and len(table) == 22
        assert all(type(row) is bytes and len(row) == 256 and len(set(row)) > 1
                   for row in table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = 0
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            initial, events = pair
            assert type(initial) is int and 0 <= initial < 256
            assert type(events) is bytes and len(events) <= 65_536
            assert all(e < len(table) for e in events)
            total += len(events)
        assert 32_768 <= total <= 262_144
        saved.append(verify(label, table, histories))
        verify(label, table, histories[::-1])
        if seed == 1:
            first = label, table, histories
        else:
            assert (label, table) == first[:2] and histories != first[2]
        assert data == cases(seed)
        print(seed, len(histories), "histories,", total, "events")
    edges(label, table)
    assert all(result == expected for result, expected in saved)
    print("OK")


if __name__ == "__main__":
    check()
