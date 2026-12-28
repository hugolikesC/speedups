"""Compare the specialist with a complete chronological replay."""

from workload import cases, special


def _check(label, table, batch):
    expected = []
    for initial, events in batch:
        state = initial
        for event in events:
            state = table[event][state]
        expected.append(state)
    actual = special(label, table, batch)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == tuple(expected)
    return actual, tuple(expected)


def _sample(seed):
    sample = cases(seed)
    assert type(sample) is dict and len(sample) == 1 and sample == cases(seed)
    label, pair = next(iter(sample.items()))
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    assert type(pair) is tuple and len(pair) == 2
    table, histories = pair
    assert type(table) is tuple and len(table) == 256
    assert type(histories) is tuple and len(histories) == 72
    for row in table:
        assert type(row) is bytes and len(row) == 256 and len(set(row)) > 1
    for history in histories:
        assert type(history) is tuple and len(history) == 2
        state, events = history
        assert type(state) is int and 0 <= state < 256
        assert type(events) is bytes and len(events) <= 65536
    lengths = [len(data) for _, data in histories]
    assert sum(n <= 12 for n in lengths) == 40
    assert sum(30 <= n <= 480 for n in lengths) == 20
    assert sum(3000 <= n <= 10200 for n in lengths) == 12
    assert 32768 <= sum(lengths) <= 262144
    saved = _check(label, table, histories)
    print("seed", seed, "sessions", len(histories), "samples", sum(lengths))
    return label, table, histories, saved


def _edges(label, table):
    _check(label, table, ())
    _check(label, table, tuple((s, b"") for s in range(256)))
    for event, row in enumerate(table):
        single = bytes((event,))
        assert all(row[s] == (s + event + 1) >> 1 for s in range(256))
        _check(label, table, tuple((s, single) for s in range(256)))
        # Every possible starting state at the eight-sample boundary.
        _check(label, table, tuple((s, single * 8) for s in range(256)))
    stream = bytes((0, 255, 1, 254, 128, 127, 64, 12, 211, 99, 3, 7))
    _check(label, table, tuple((s, stream[:n]) for n in range(len(stream) + 1)
                               for s in (0, 1, 127, 128, 254, 255)))
    # Adjacent fixed points can preserve a difference for the entire log.
    stable = bytes((73,)) * 65536
    result, _ = _check(label, table, ((73, stable), (74, stable),
                                     (0, b"\xff" * 100), (255, b"\x00" * 100)))
    assert result == (73, 74, 255, 1)


def main():
    label, table, first, saved = _sample(1)
    other_label, other_table, second, another = _sample(2)
    assert (label, table) == (other_label, other_table) and first != second
    _edges(label, table)
    _check(label, table, tuple(reversed(first)))
    assert saved[0] == saved[1] and another[0] == another[1]
    print("Chronological replay, all transitions and edge cases passed.")


if __name__ == "__main__":
    main()
