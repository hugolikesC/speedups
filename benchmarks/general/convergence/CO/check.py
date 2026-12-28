"""Differential checks for the volleyball serving panel."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    answers = []
    for state, events in histories:
        for code in events:
            state = table[code][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    assert special(label, table, histories[::-1]) == expected[::-1]
    return actual, expected


def main():
    saved = []
    samples = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        label, (table, histories) = next(iter(data.items()))
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
        assert type(table) is tuple and len(table) == 8
        for row in table:
            assert type(row) is bytes and len(row) == 72 and max(row) < 72
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        assert 32768 <= sum(len(seq) for _, seq in histories) <= 262144
        for h in histories:
            assert type(h) is tuple and len(h) == 2
            state, seq = h
            assert type(state) is int and 0 <= state < 72
            assert type(seq) is bytes and len(seq) <= 65536 and all(e < 8 for e in seq)
        samples.append((label, table, histories))
        saved.append(verify(label, table, histories))
        print(seed, len(histories), sum(len(seq) for _, seq in histories))

    assert samples[0][:2] == samples[1][:2] and samples[0][2] != samples[1][2]
    assert verify(label, table, ())[0] == ()
    for state in range(72):
        for size in range(4):
            histories = tuple((state, bytes(v)) for v in product(range(8), repeat=size))
            verify(label, table, histories)
    extra = ((0, bytes((1, 1, 2, 1, 4))), (71, bytes((5, 7)) * 127),
             (0, bytes((1, 0)) * 300), (31, bytes((2, 3)) * 173),
             (12, bytes((3, 7, 4, 5, 0, 6, 4, 1)) * 19), (71, b''))
    assert verify(label, table, extra)[0][0] == 17
    assert all(old == expected for old, expected in saved)
    print("OK")


if __name__ == "__main__":
    main()
