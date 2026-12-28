"""Check the encoded sorter states against chronological table replay."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    answers = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def compare(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(s) is int for s in actual)
    assert actual == expected
    return actual


def validate(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    label, data = next(iter(jobs.items()))
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(data) is tuple
    table, histories = data
    assert type(table) is tuple and len(table) == 7
    assert all(type(t) is bytes and len(t) == 36 and max(t) < 36 for t in table)
    assert [e for e, row in enumerate(table) if len(set(row)) == 1] == [2]
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = resets = 0
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, log = pair
        assert type(initial) is int and 0 <= initial < 36
        assert type(log) is bytes and len(log) <= 65536 and max(log) < 7
        assert all(len(run) >= 800 for run in log.split(b"\x02"))
        total += len(log)
        resets += log.count(2)
    assert 32768 <= total <= 262144 and 0 < resets <= 2 * len(histories)
    return label, table, histories, compare(label, table, histories)


def edges(label, table):
    assert compare(label, table, ()) == ()
    empty = tuple((s, b"") for s in range(36))
    assert compare(label, table, empty) == tuple(range(36))
    for state in range(36):
        for length in (1, 2, 3):
            batch = tuple((state, bytes(seq)) for seq in product(range(7), repeat=length))
            compare(label, table, batch)
    examples = (
        (10, bytes((0, 2, 4, 0, 0, 1, 6))),
        (0, bytes((0, 1))),
        (0, bytes((1, 0))),
        (35, bytes((2, 2))),
        (0, bytes((6, 6, 6, 6, 6))),
        (27, bytes((0, 1, 6, 3))),
        (11, b"\x00" * 65536),
    )
    assert compare(label, table, examples) == (21, 9, 5, 0, 3, 11, 7)


def main():
    first = validate(1)
    second = validate(2)
    assert first[:2] == second[:2] and first[2] != second[2]
    edges(*first[:2])
    for label, table, histories, saved in (second, first):
        assert replay(table, histories) == saved
        assert compare(label, table, histories[::-1]) == saved[::-1]
    print("Both seeds, all short sequences, boundaries and saved replies passed.")


if __name__ == "__main__":
    main()
