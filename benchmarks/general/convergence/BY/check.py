"""Verify generator constraints, the physical rules and complete ordered results."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    results = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        results.append(state)
    return tuple(results)


def compare(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def validate(table, histories):
    assert type(table) is tuple and len(table) == 8
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 97 and max(row) < 97
        assert len(set(row)) > 1
        limit = 1 << (event % 4)
        for initial, final in enumerate(row):
            if event < 4:
                assert final == initial + min(96 - initial, limit)
            else:
                assert final == initial - min(initial, limit)

    assert type(histories) is tuple and len(histories) == 97
    assert sorted(s for s, _ in histories) == list(range(97))
    total = 0
    for pair in histories:
        assert type(pair) is tuple
        initial, events = pair
        assert type(initial) is int and type(events) is bytes
        assert 400 <= len(events) <= 1299 and max(events) < len(table)
        total += len(events)
    assert 32768 <= total <= 262144
    return total


def boundaries(label, table):
    compare(label, table, ())
    states = range(97)
    for n in range(3):
        histories = tuple((s, bytes(word)) for word in product(range(8), repeat=n)
                          for s in states)
        compare(label, table, histories)

    # Equal net moves can leave different counts after a blocked transfer.
    ordered = ((95, bytes((3, 5))), (95, bytes((5, 3))),
               (1, bytes((7, 1))), (1, bytes((1, 7))))
    assert compare(label, table, ordered)[0] == (94, 96, 2, 0)

    fill = bytes([3]) * 12
    empty = bytes([7]) * 12
    paths = (fill, empty, fill + empty, empty + fill,
             bytes([3]) * 11 + bytes((3, 4)), bytes([7]) * 11 + bytes((7, 0)),
             bytes((1, 3)) * 10 + bytes((6, 5)), bytes((5, 7)) * 10 + bytes((2, 1)))
    compare(label, table, tuple((s, path) for path in paths for s in states))
    balanced = bytes((0, 4)) * 32768
    compare(label, table, ((96, balanced), (0, balanced), (48, balanced)))


def main():
    retained = []
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        (label, payload), = data.items()
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and label.isprintable()
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple
        table, histories = payload
        total = validate(table, histories)
        if previous is not None:
            assert (label, table) == previous[:2] and histories != previous[2]
        previous = label, table, histories
        retained.append(compare(label, table, histories))
        print("seed", seed, "histories", len(histories), "events", total)
    boundaries(label, table)
    assert all(actual == expected for actual, expected in retained)
    print("All checks passed.")


if __name__ == "__main__":
    main()
