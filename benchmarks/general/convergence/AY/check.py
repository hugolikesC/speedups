"""Check the table and compare every reply with chronological evaluation."""

from workload import cases, special


def reference(table, histories):
    results = []
    for start, events in histories:
        state = start
        for event in events:
            state = table[event][state]
        results.append(state)
    return tuple(results)


def compare(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def sample(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
    (label, job), = batch.items()
    assert type(label) is str and 1 <= len(label) <= 80
    assert all(c.isascii() and (c.isalpha() or c in " -") for c in label)
    assert type(job) is tuple and len(job) == 2
    table, histories = job
    assert type(table) is tuple and len(table) == 256
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 256 and min(row) != max(row)
        for old, value in enumerate(row):
            assert value == max(old, event) - abs(old - event) // 2
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        state, events = pair
        assert type(state) is int and 0 <= state < 256
        assert type(events) is bytes and len(events) <= 65536
    assert 32768 <= sum(len(seq) for _, seq in histories) <= 262144
    return label, table, histories


def main():
    label, table, first = sample(1)
    saved = [compare(label, table, first)]
    other, again, second = sample(2)
    assert label == other and table == again and first != second
    saved.append(compare(label, again, second))

    compare(label, table, ())
    compare(label, table, tuple((x, b"") for x in range(256)))
    for event in range(256):
        one = bytes((event,))
        compare(label, table, tuple((state, one) for state in range(256)))

    # Exercise every possible threshold, including exact ties and partial
    # blocks on either side of the eight-sample boundary.
    for level in range(256):
        data = bytes((level,)) * 96
        compare(label, table, tuple((start, data[:n])
                                  for start in (0, level, min(255, level + 1), 255)
                                  for n in (1, 7, 8, 9, 39, 40, 41, 42, 72, 73, 96)))

    # Neither of these starting values loses its influence in this pattern.
    alternating = bytes((140, 110)) * 32768
    edges = ((120, alternating), (121, alternating), (255, bytes(65536)),
             (0, bytes(range(256))), (1, bytes(reversed(range(256)))),
             (120, alternating))
    actual, _ = compare(label, table, edges)
    assert actual[:3] == (120, 121, 1)
    assert all(actual == expected for actual, expected in saved)
    print("OK")


if __name__ == "__main__":
    main()
