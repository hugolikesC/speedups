"""Offline differential checks of complete ring line histories."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    answers = []
    for start, stream in histories:
        state = start
        for code in stream:
            state = table[code][state]
        answers.append(state)
    return tuple(answers)


def compare(label, table, histories):
    expected = reference(table, histories)
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected
    return answer


def generated(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    label, = data
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    job = data[label]
    assert type(job) is tuple and len(job) == 2
    table, histories = job
    assert type(table) is tuple and len(table) == 8
    assert all(type(row) is bytes and len(row) == 144 and max(row) < 144
               for row in table)
    assert tuple(len(set(row)) for row in table) == (144, 144, 144, 3, 3, 48, 48, 48)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, events = pair
        assert type(initial) is int and 0 <= initial < 144
        assert type(events) is bytes and len(events) <= 65536
        assert all(code < 8 for code in events)
        total += len(events)
    assert 32768 <= total <= 262144
    answer = compare(label, table, histories)
    assert compare(label, table, histories[::-1]) == answer[::-1]
    print("Seed", seed, len(histories), "histories", total, "events")
    return label, table, histories, answer


def main():
    label, table, histories, saved = generated(1)
    name, other_table, other_histories, other_saved = generated(2)
    assert name == label and table == other_table and histories != other_histories
    assert compare(label, table, ()) == ()

    # Every initial state with the empty history and all one- and two-step paths.
    words = (b"",) + tuple(bytes((code,)) for code in range(8))
    words += tuple(bytes(pair) for pair in product(range(8), repeat=2))
    for s in range(144):
        compare(label, table, tuple((s, word) for word in words))

    # Independent examples with wraparound and both orders of the controls.
    examples = ((23, bytes((0, 6, 1, 2, 0))), (119, bytes((6, 2, 1, 4, 1))),
                (0, bytes((4, 7, 1, 2, 0))), (24, b""))
    assert compare(label, table, examples) == (73, 94, 119, 24)
    run = bytes((2, 1, 0, 2, 1, 1, 2, 0)) * 8192
    compare(label, table, ((143, run), (2, bytes(range(8)) * 20),
                           (1, bytes((7, 3, 4, 3, 2, 2))), (143, run)))
    assert saved == reference(table, histories)
    assert other_saved == reference(other_table, other_histories)
    print("All ticket machine checks passed.")


if __name__ == "__main__":
    main()
