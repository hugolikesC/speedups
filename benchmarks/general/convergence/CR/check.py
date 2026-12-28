"""Check the routing specialist with a chronological table interpreter."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    expected = replay(table, histories)
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected
    return answer, expected


def inspect_sample(seed):
    sample = cases(seed)
    assert type(sample) is dict and len(sample) == 1 and sample == cases(seed)
    label, = sample
    assert type(label) is str and label == "service-desk-round-robin"
    pair = sample[label]
    assert type(pair) is tuple and len(pair) == 2
    table, histories = pair
    assert type(table) is tuple and len(table) == 5
    for row in table:
        assert type(row) is bytes and len(row) == 40 and max(row) < 40
        assert len(set(row)) > 1
    for state in range(40):
        a, b = divmod(state, 5)
        one = ((a + 1) % 8) * 5
        two = (b + 1) % 5
        assert tuple(t[state] for t in table) == (one + b, a * 5 + two,
                                                   one + two, b, a * 5)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for item in histories:
        assert type(item) is tuple and len(item) == 2
        initial, events = item
        assert type(initial) is int and 0 <= initial < 40
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < 5 for event in events)
        total += len(events)
    assert 32768 <= total <= 262144
    print(seed, len(histories), "histories,", total, "event bytes")
    return label, table, histories


def main():
    label, table, first = inspect_sample(1)
    other, table2, second = inspect_sample(2)
    assert label == other and table == table2 and first != second
    saved = [verify(label, table, first), verify(other, table2, second)]
    verify(label, table, ())
    for size in range(4):
        for codes in product(range(5), repeat=size):
            histories = tuple((state, bytes(codes)) for state in range(40))
            verify(label, table, histories)
    example = (17, bytes((0, 2, 3, 1, 0)))
    assert verify(label, table, (example,))[0] == (9,)
    boundary = ((39, bytes((2,)) * 65536), (7, b""), example,
                (38, bytes((3, 2, 4, 0)) * 16384),
                (37, bytes((2, 2, 4, 3, 4, 4))), example)
    verify(label, table, boundary)
    verify(label, table, boundary[::-1])
    assert all(got == expected for got, expected in saved)
    print("OK")


if __name__ == "__main__":
    main()
