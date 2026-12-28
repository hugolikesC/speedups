"""Compare the register shortcut with chronological table replay."""

from workload import cases, special


def reference(table, histories):
    answers = []
    for initial, samples in histories:
        state = initial
        for event in samples:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    expected = reference(table, histories)
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected
    return answer, expected


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1
        assert batch == cases(seed)
        label, payload = next(iter(batch.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        if previous is not None:
            assert (label, table) == previous[:2] and histories != previous[2]
        previous = label, table, histories
        assert type(table) is tuple and len(table) == 256
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            initial, samples = pair
            assert type(initial) is int and 0 <= initial < 180
            assert type(samples) is bytes and len(samples) <= 65536
        total = sum(len(samples) for _, samples in histories)
        assert 32768 <= total <= 262144
        saved.append(verify(label, table, histories))
        verify(label, table, histories[::-1])
        print(seed, len(histories), total)

    for watts, row in enumerate(table):
        assert type(row) is bytes and len(row) == 180
        assert sorted(row) == list(range(180))
        # Independent physical units check in joules.
        for initial, result in enumerate(row):
            assert 2 * result == (2 * initial + 2 * watts) % 360
        single = tuple((i, bytes((watts,))) for i in range(180))
        verify(label, table, single)

    verify(label, table, ())
    verify(label, table, tuple((i, b"") for i in range(179, -1, -1)))
    readings = bytes((4, 9, 0, 6))
    example = ((178, readings), (0, readings), (179, bytes((255,))))
    assert verify(label, table, example)[0] == (17, 19, 74)
    common = bytes(range(256))
    finals, _ = verify(label, table, tuple((i, common) for i in range(180)))
    assert len(set(finals)) == 180
    verify(label, table, ((0, b""), (179, b"\xff" * 65536), (17, b"\x00" * 31)))
    assert all(actual == expected for actual, expected in saved)
    print("All single transitions, batches, boundary cases and saved replies passed")


if __name__ == "__main__":
    main()
