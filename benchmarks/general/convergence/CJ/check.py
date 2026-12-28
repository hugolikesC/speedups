"""Differential and structural checks for the sorter workload."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    result = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def compare(label, table, histories):
    expected = reference(table, histories)
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(s) is int for s in answer)
    assert answer == expected
    return answer, expected


def validate(table, histories):
    assert type(table) is tuple and len(table) == 6
    for transition in table:
        assert type(transition) is bytes and len(transition) == 128
        assert max(transition) < 128 and len(set(transition)) > 1
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for item in histories:
        assert type(item) is tuple and len(item) == 2
        initial, events = item
        assert type(initial) is int and 0 <= initial < 128
        assert type(events) is bytes and len(events) <= 65536
        assert all(code < 6 for code in events)
        total += len(events)
    assert 32768 <= total <= 262144
    return total


def edges(label, table):
    compare(label, table, ())
    starts = tuple(range(128))
    compare(label, table, tuple((s, b"") for s in starts))
    for length in (1, 2, 3):
        for codes in product(range(6), repeat=length):
            compare(label, table, tuple((s, bytes(codes)) for s in starts))

    trips = (
        (63, bytes((0, 4, 1))),
        (0, bytes((2,))),
        (64, bytes((3,))),
        (96, bytes((5, 2))),
        (0, bytes((4,)) + bytes((1,)) * 32 + bytes((5,))),
        (1, bytes((4, 5, 4))),
        (63, bytes((0, 4, 1))),
    )
    verified, _ = compare(label, table, trips)
    assert verified == (65, 63, 127, 31, 32, 1, 65)
    compare(label, table, ((126, b"\x01" * 65536), (0, b"\x04\x05" * 512),
                           (1, b"\x02" * 1025 + b"\x04")))


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        label, payload = next(iter(data.items()))
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        total = validate(table, histories)
        if previous is not None:
            assert previous[:2] == (label, table) and histories != previous[2]
        previous = label, table, histories
        saved.append(compare(label, table, histories))
        compare(label, table, histories[::-1])
        print("Seed", seed, "histories", len(histories), "events", total)
    edges(label, table)
    assert all(a == b for a, b in saved)
    print("All checks passed")


if __name__ == "__main__":
    main()
