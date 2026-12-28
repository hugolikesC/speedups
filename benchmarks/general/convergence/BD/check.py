"""Check all cursor transitions and compare whole histories with table replay."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    answers = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(state) is int for state in actual)
    assert actual == expected
    return actual


def step(state, event):
    # Independent layout rule. Expand a tab into ordinary blank cells.
    row, used = divmod(state, 25)
    if event == 3:
        return 0
    if event == 2:
        return (row + 1) % 10 * 25
    for _ in range(4 - used % 4 if event == 1 else 1):
        if used == 24:
            row, used = (row + 1) % 10, 0
        used += 1
    return row * 25 + used


def edges(label, table):
    assert verify(label, table, ()) == ()
    singles = []
    for state in range(250):
        singles.append((state, b""))
        for event in range(4):
            assert table[event][state] == step(state, event)
            singles.append((state, bytes((event,))))
    verify(label, table, tuple(singles))
    for state in (0, 3, 21, 24, 225, 248, 249):
        short = tuple((state, bytes(events)) for events in product(range(4), repeat=4))
        verify(label, table, short)

    tricky = ((249, b"\x00"), (249, b"\x02"), (249, b"\x01"),
              (247, b"\x01\x00\x02"), (123, b"\x03\x03"),
              (0, bytes(240)), (0, bytes(241)), (72, b"\x02" * 10),
              (117, b"\x01" * 91 + b"\x03"), (249, b"\x00"))
    assert verify(label, table, tricky) == (1, 0, 4, 25, 0, 249, 1, 50, 0, 1)
    verify(label, table, ((0, bytes(65536)), (24, b"\x02" * 4096),
                          (247, b"\x03" + b"\x01" * 4096)))


def main():
    prior = None
    retained = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and cases(seed) == jobs
        (label, job), = jobs.items()
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and label.isprintable()
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(job) is tuple
        table, histories = job
        assert type(table) is tuple and len(table) == 4
        assert all(type(t) is bytes and len(t) == 250 and max(t) < 250 for t in table)
        assert [i for i, t in enumerate(table) if len(set(t)) == 1] == [3]
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = 0
        for history in histories:
            assert type(history) is tuple
            state, events = history
            assert type(state) is int and 0 <= state < 250
            assert type(events) is bytes and len(events) <= 65536
            assert all(code < 4 for code in events)
            total += len(events)
        assert 32768 <= total <= 262144
        if prior is None:
            edges(label, table)
        else:
            assert prior[:2] == (label, table) and histories != prior[2]
        prior = label, table, histories
        saved = verify(label, table, histories)
        retained.append((saved, reference(table, histories)))
        assert verify(label, table, histories[::-1]) == saved[::-1]
        print(seed, len(histories), "histories,", total, "events,",
              sum(e.count(3) for _, e in histories), "page breaks")
    assert all(actual == wanted for actual, wanted in retained)
    print("All pagination checks passed.")


if __name__ == "__main__":
    main()
