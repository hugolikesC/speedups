"""Check scoreboard transitions and the full ordered batch result."""

from workload import cases, special


def counter_states():
    # Independent numbering by four counts, without sorting any events.
    return tuple((dots, runs, boundaries, n - dots - runs - boundaries)
                 for n in range(7)
                 for dots in range(n, -1, -1)
                 for runs in range(n - dots, -1, -1)
                 for boundaries in range(n - dots - runs, -1, -1))


def verify_table(table):
    states = counter_states()
    ids = {counts: i for i, counts in enumerate(states)}
    assert type(table) is tuple and len(table) == 5
    for code, transitions in enumerate(table):
        assert type(transitions) is bytes and len(transitions) == len(states) == 210
        for i, counts in enumerate(states):
            after = list(counts)
            if code != 4:
                if sum(counts) == 6:
                    after = [0, 0, 0, 0]
                after[code] += 1
            assert transitions[i] == ids[tuple(after)], (code, i, counts)


def reference(table, histories):
    answers = []
    for initial, events in histories:
        state = initial
        for code in events:
            state = table[code][state]
        answers.append(state)
    return tuple(answers)


def check_batch(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected
    assert special(label, table, histories[::-1]) == expected[::-1]
    assert actual == expected
    return actual, expected


def generated(seed):
    job = cases(seed)
    assert type(job) is dict and len(job) == 1 and job == cases(seed)
    label, payload = next(iter(job.items()))
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 80 and not set(label).intersection("[]|")
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    verify_table(table)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for item in histories:
        assert type(item) is tuple and len(item) == 2
        initial, events = item
        assert type(initial) is int and 0 <= initial < 210
        assert type(events) is bytes and len(events) <= 65536
        assert all(code < len(table) for code in events)
    sizes = [len(events) for _, events in histories]
    assert 32768 <= sum(sizes) <= 262144 and min(sizes) <= 2 and max(sizes) >= 480
    assert any(i != 0 for i, _ in histories)
    saved = check_batch(label, table, histories)
    print("Seed", seed, "histories", len(sizes), "bytes", sum(sizes),
          "range", min(sizes), max(sizes), "empty starts",
          sum(i == 0 for i, _ in histories))
    return label, table, histories, saved


def main():
    label, table, first, saved = generated(1)
    label2, table2, second, _ = generated(2)
    assert label == label2 and table == table2 and first != second
    check_batch(label, table, ())
    check_batch(label, table, tuple((i, b"") for i in range(210)))
    check_batch(label, table, tuple((i, bytes((c,))) for i in range(210) for c in range(5)))

    pattern = bytes((4, 0, 3, 1, 4, 2, 0, 1, 4, 4, 2, 3, 0, 3, 2, 2, 1, 4))
    for n in range(2, len(pattern) + 1):
        check_batch(label, table, tuple((i, pattern[:n]) for i in range(210)))
    extras = bytes([4]) * 65536
    check_batch(label, table, ((209, extras), (1, b"\x02" + extras[1:]),
                               (126, extras[1:] + b"\x01"), (0, bytes(65536))))
    assert saved[0] == saved[1]
    print("All 1050 transitions, empty inputs, rollovers and retained answers passed.")


if __name__ == "__main__":
    main()
