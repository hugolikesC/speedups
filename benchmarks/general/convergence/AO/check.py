"""Differential checks for the two independent dispatch rotations."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def compare(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple
    assert all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def generated(seed):
    sample = cases(seed)
    assert type(sample) is dict and len(sample) == 1
    label, job = next(iter(sample.items()))
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    assert type(job) is tuple and len(job) == 2
    table, histories = job
    assert type(table) is tuple and len(table) == 2
    for event in table:
        assert type(event) is bytes and len(event) == 48
        # Every transition is one-to-one, so every history is too.
        assert sorted(event) == list(range(48))
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        start, log = pair
        assert type(start) is int and 0 <= start < 48
        assert type(log) is bytes and len(log) <= 65536
        assert all(code < 2 for code in log)
        total += len(log)
    assert 32768 <= total <= 262144
    assert sample == cases(seed)
    print("Seed", seed, "histories", len(histories), "events", total)
    return label, table, histories


def main():
    label, table, one = generated(1)
    name, other, two = generated(2)
    assert name == label and other == table and one != two
    saved = [compare(label, table, one), compare(name, other, two)]
    compare(label, table, ())
    for length in range(7):
        for word in product((0, 1), repeat=length):
            events = bytes(word)
            batch = tuple((s, events) for s in range(48))
            actual, _ = compare(label, table, batch)
            assert len(set(actual)) == 48

    example = (47, bytes((0, 1, 0, 0, 1)))
    edges = (example, (20, b""), (47, b"\x00" * 8), (0, b"\x01" * 6),
             (8, b"\x00" * 65536), (31, b"\x01" * 65536), example)
    answer, _ = compare(label, table, edges)
    assert answer[:4] == (10, 20, 47, 0)
    assert answer[-1] == 10
    assert compare(label, table, one[::-1])[0] == saved[0][0][::-1]
    for actual, expected in saved:
        assert actual == expected and all(type(x) is int for x in actual)
    print("Ordered replies, permutations, short histories and retained answers passed.")


if __name__ == "__main__":
    main()
