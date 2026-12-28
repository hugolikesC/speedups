"""Exact differential checks for the event histories."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    out = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        out.append(state)
    return tuple(out)


def verify(label, table, histories):
    expected = reference(table, histories)
    result = special(label, table, histories)
    if (type(result) is not tuple or any(type(x) is not int for x in result)
            or result != expected):
        raise AssertionError("incorrect ordered result or output type")
    return result, expected


def generated(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1
    label, pair = next(iter(batch.items()))
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    assert type(pair) is tuple and len(pair) == 2
    table, histories = pair
    assert type(table) is tuple and len(table) == 3
    assert all(type(row) is bytes and len(row) == 96 and max(row) < 96
               for row in table)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    size = resets = 0
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        start, events = pair
        assert type(start) is int and 0 <= start < 96
        assert type(events) is bytes and len(events) <= 65536
        assert all(e < 3 for e in events)
        size += len(events)
        resets += events.count(2)
    assert 32768 <= size <= 262144
    saved = verify(label, table, histories)
    assert batch == cases(seed)
    print("seed", seed, "histories", len(histories), "events", size, "resets", resets)
    return label, table, histories, saved


def edges(label, table):
    verify(label, table, ())
    # Check every transition against the physical rules as well as replay.
    for start in range(96):
        reverse, position = divmod(start, 48)
        step = -1 if reverse else 1
        assert table[0][start] == (position + step) % 48 + 48 * reverse
        assert table[1][start] == position + 48 * (1 - reverse)
        assert table[2][start] == 0
        short = tuple((start, bytes(p)) for n in range(5)
                      for p in product(range(3), repeat=n))
        verify(label, table, short)
    example = ((47, bytes((0, 1, 0, 0))), (93, bytes((2, 0, 0, 0))))
    assert verify(label, table, example)[0] == (94, 3)
    long = ((95, b'\x00' * 65536), (27, b'\x01' * 65536),
            (13, b'\x02' * 65536), (1, b'\x00\x01' * 32768))
    verify(label, table, long + example + example[::-1])


def main():
    label, table, first, saved1 = generated(1)
    other, same, second, saved2 = generated(2)
    assert label == other and table == same and first != second
    edges(label, table)
    assert saved1[0] == saved1[1] and saved2[0] == saved2[1]
    print("All checks passed")


if __name__ == "__main__":
    main()
