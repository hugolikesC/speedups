"""Check the printed-page policy and the specialist independently."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def compare(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def edges(label, table):
    compare(label, table, ())
    for event in (b"", b"\x00", b"\x01"):
        compare(label, table, tuple((s, event) for s in range(121)))

    # All words at the boundary of the two paths, including mixed orders.
    for n in (8, 9, 10):
        for head in product((0, 1), repeat=n - 5):
            histories = tuple((s, bytes(head + tail))
                              for tail in product((0, 1), repeat=5)
                              for s in (0, 1, 96, 120))
            compare(label, table, histories)

    grant = b"\x01"
    for events in (bytes(119), bytes(120), bytes(121), grant * 130,
                   (grant + bytes(24)) * 100, (bytes(24) + grant) * 100,
                   bytes(121) + grant + bytes(4), grant * 5 + bytes(33)):
        compare(label, table, tuple((s, events) for s in range(121)))

    example = ((118, grant + bytes(9)), (118, bytes(9) + grant))
    assert compare(label, table, example)[0] == (111, 120)


def main():
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        (label, payload), = jobs.items()
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 1 <= len(label) <= 80 and all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(table) is tuple and len(table) == 2
        for row in table:
            assert type(row) is bytes and len(row) == 121 and max(row) <= 120
            assert len(set(row)) > 1
        for s in range(121):
            assert table[0][s] == (s - 1 if s else 0)
            assert table[1][s] == (s + 24 if s < 96 else 120)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            state, events = pair
            assert type(state) is int and 0 <= state <= 120
            assert type(events) is bytes and len(events) <= 65536
            assert set(events) <= {0, 1}
        lengths = [len(events) for _, events in histories]
        assert 32768 <= sum(lengths) <= 262144
        assert min(lengths) <= 8 and max(lengths) >= 2000
        saved.append(compare(label, table, histories))
        compare(label, table, histories[::-1])
        if seed == 1:
            previous = label, table, histories
        else:
            assert (label, table) == previous[:2] and histories != previous[2]
        print(seed, len(histories), sum(lengths), min(lengths), max(lengths))
    edges(label, table)
    assert all(answer == expected for answer, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
