"""Differential checks against chronological replay and separate ledger rules."""

from workload import cases, special


def replay(table, histories):
    results = []
    for initial, events in histories:
        current = initial
        for event in events:
            current = table[event][current]
        results.append(current)
    return tuple(results)


def transition(state, code):
    shelf, pending = state >> 4, state & 15
    if code == 0:
        shelf = max(0, shelf - 1)
    elif code == 1:
        shelf = max(0, shelf - 2)
    elif code == 2:
        shelf = min(15, shelf + 1)
    elif code == 3:
        shelf = min(15, shelf + 4)
    elif code == 4:
        pending = min(15, pending + 1)
    elif code == 5:
        pending = max(0, pending - 1)
    elif code < 22:
        shelf = code - 6
    else:
        pending = code - 22
    return (shelf << 4) | pending


def verify(label, table, histories):
    expected = replay(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(s) is int for s in result)
    assert result == expected
    return result, expected


def inspect_case(job):
    assert type(job) is dict and len(job) == 1
    label, = job
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(job[label]) is tuple
    table, histories = job[label]
    assert type(table) is tuple and len(table) == 38
    assert all(type(t) is bytes and len(t) == 256 and len(set(t)) > 1 for t in table)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for item in histories:
        assert type(item) is tuple
        s, events = item
        assert type(s) is int and 0 <= s < 256
        assert type(events) is bytes and len(events) <= 65536
        assert all(e < len(table) for e in events)
        total += len(events)
    assert 32768 <= total <= 262144
    return label, table, histories, total


def main():
    saved = []
    for seed in (1, 2):
        job = cases(seed)
        label, table, histories, total = inspect_case(job)
        assert cases(seed) == job
        if seed == 1:
            first = label, table, histories
        else:
            assert (label, table) == first[:2] and histories != first[2]
        saved.append(verify(label, table, histories))
        print("Seed", seed, len(histories), "histories,", total, "events")

    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(256)))
    for code, row in enumerate(table):
        assert tuple(row) == tuple(transition(s, code) for s in range(256))
        verify(label, table, tuple((s, bytes((code,))) for s in range(256)))

    patterns = ((0, 4, 11, 3, 5), (3, 1), (1, 3), (4, 5), (5, 4),
                (0, 37, 1, 4, 22, 2), (4, 6, 4, 21, 5), (37, 6, 0, 5),
                (21, 22, 37, 6), (22, 21, 6, 37), (5, 0, 3, 4) * 100)
    assert special(label, table, ((66, bytes(patterns[0])),)) == (146,)
    mixed = tuple((s, bytes(p)) for p in patterns for s in (0, 15, 16, 71, 240, 255))
    saved.append(verify(label, table, mixed + mixed[::-1]))
    verify(label, table, tuple((255, bytes((a, b))) for a in range(38) for b in range(38)))
    assert all(result == expected for result, expected in saved)
    print("All transition and history checks passed")


if __name__ == "__main__":
    main()
