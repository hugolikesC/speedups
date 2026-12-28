"""Check the monitor model, generated histories and the manual solver."""

from workload import cases, special


def reference(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def main():
    saved = []
    original = None
    for seed in (1, 2):
        result = cases(seed)
        assert type(result) is dict and len(result) == 1
        label, = result
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        job = result[label]
        assert type(job) is tuple and len(job) == 2
        table, histories = job
        if original is None:
            original = label, table, histories
        else:
            assert (label, table) == original[:2] and histories != original[2]
        assert type(table) is tuple and len(table) == 102
        assert all(type(t) is bytes and len(t) == 240 and max(t) < 240 for t in table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = clears = 0
        for history in histories:
            assert type(history) is tuple and len(history) == 2
            start, events = history
            assert type(start) is int and 0 <= start < 240
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 102 for e in events)
            total += len(events)
            clears += events.count(101)
            assert all(len(block) >= 600 for block in events.split(bytes([101])))
        assert 32768 <= total <= 262144 and clears > 0
        saved.append(verify(label, table, histories))
        assert result == cases(seed)
        print(seed, len(histories), "histories,", total, "events,", clears, "clears")

    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(240)))
    for event, successors in enumerate(table):
        for s, state in enumerate(successors):
            expected = 0 if event == 101 else (s * 15 + event * 15) % 3600 // 15
            assert state == expected
        verify(label, table, tuple((s, bytes([event])) for s in range(240)))

    edge = ((239, bytes([1])), (237, bytes([2, 3])), (50, bytes([100, 101])),
            (20, bytes([101, 101, 100, 100, 100])), (75, b""),
            (128, bytes([100]) * 65536), (23, bytes([101]) + bytes(65535)),
            (238, bytes([101, 99, 101, 1])), (237, bytes([2, 3])))
    saved.append(verify(label, table, edge))
    assert saved[-1][0][:5] == (0, 2, 0, 60, 75)
    verify(label, table, edge[::-1])
    for actual, expected in saved:
        assert actual == expected
    print("Single transitions, boundary cases and saved answers passed.")


if __name__ == "__main__":
    main()
