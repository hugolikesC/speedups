"""Check the display rules and compare the specialist to chronological replay."""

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
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    return result


def check_rules(label, table):
    assert type(table) is tuple and len(table) == 10
    assert all(type(row) is bytes and len(row) == 241 and max(row) < 241
               for row in table)
    assert [e for e, row in enumerate(table) if len(set(row)) == 1] == [9]
    for state in range(241):
        balls, flag = divmod(state, 2)
        for event in range(10):
            if event == 9:
                expected = 0
            elif balls == 120:
                expected = 240
            elif event == 8:
                expected = 2 * balls + 1
            elif event == 7:
                expected = 2 * balls + flag
            else:
                expected = 2 * (balls + 1)
            assert table[event][state] == expected
    singles = tuple((s, bytes((e,))) for s in range(241) for e in range(10))
    verify(label, table, singles)
    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(241)))


def main():
    prior = None
    saved = []
    for seed in (1, 2):
        suite = cases(seed)
        assert type(suite) is dict and len(suite) == 1 and suite == cases(seed)
        ((label, sample),) = suite.items()
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(word.isalpha() for word in label.split("-"))
        table, histories = sample
        assert type(sample) is type(histories) is tuple and 8 <= len(histories) <= 128
        for item in histories:
            s, events = item
            assert type(item) is tuple and type(s) is int and 0 <= s < 241
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < len(table) for e in events)
        size = sum(len(events) for _, events in histories)
        assert 32768 <= size <= 262144
        if prior is None:
            check_rules(label, table)
        else:
            assert (label, table) == prior[:2] and histories != prior[2]
        prior = label, table, histories
        saved.append((verify(label, table, histories), replay(table, histories)))
        print(seed, len(histories), "histories", size, "events",
              sum(events.count(9) for _, events in histories), "innings starts")

    # All length-four combinations of the four distinct transition rules.
    for s in (0, 1, 12, 237, 238, 239, 240):
        verify(label, table, tuple((s, bytes(seq)) for seq in product((4, 7, 8, 9), repeat=4)))
    edge = ((11, bytes((7, 4, 8, 7))), (239, bytes((0, 8, 7))),
            (240, bytes((8, 9, 9, 7))), (1, bytes((7,)) * 65536),
            (22, bytes((8,)) * 65536), (3, bytes(65535) + bytes((9,))))
    assert verify(label, table, edge) == (13, 240, 0, 1, 23, 0)
    assert all(answer == expected for answer, expected in saved)
    print("All checks passed")


if __name__ == "__main__":
    main()
