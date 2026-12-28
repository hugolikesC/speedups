"""Check the callback replay against a chronological table walk."""

from workload import cases, special


def forward(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def check(label, table, histories):
    expected = forward(table, histories)
    got = special(label, table, histories)
    assert type(got) is tuple and all(type(s) is int for s in got)
    assert got == expected
    return got, expected


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1
    label, = jobs
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 80
    pair = jobs[label]
    assert type(pair) is tuple and len(pair) == 2
    table, histories = pair
    assert type(table) is tuple and len(table) == 2
    for row in table:
        assert type(row) is bytes and len(row) == 13
        assert max(row) < 13 and len(set(row)) > 1
    for s in range(13):
        assert table[0][s] == (s + 1 if s < 12 else 12)
        assert table[1][s] == (s - 1 if s else 0)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for item in histories:
        assert type(item) is tuple and len(item) == 2
        initial, events = item
        assert type(initial) is int and 0 <= initial < 13
        assert type(events) is bytes and len(events) <= 65536
        assert set(events) <= {0, 1}
    assert 32768 <= sum(len(events) for _, events in histories) <= 262144
    saved = check(label, table, histories)
    check(label, table, histories[::-1] + histories[:2])
    assert jobs == cases(seed)
    return label, table, histories, saved


def edges(label, table):
    assert check(label, table, ())[0] == ()
    states = range(13)
    check(label, table, tuple((s, log) for s in states for log in (b"", b"\0", b"\1")))
    for a in range(14):
        for b in range(14):
            up = b"\0" * a
            down = b"\1" * b
            check(label, table, tuple((s, log) for s in states
                                      for log in (up + down, down + up)))
    alternating = b"\0\1" * 100
    replies, _ = check(label, table, tuple((s, alternating) for s in states))
    assert replies == tuple(range(12)) + (11,)
    # The suffix fills the queue from every state and then drains four slots.
    log = alternating + b"\0" * 12 + b"\1" * 4
    assert check(label, table, tuple((s, log) for s in states))[0] == (8,) * 13
    assert check(label, table, ((11, b"\0\0\1"), (0, b"\1\0")))[0] == (11, 1)


def main():
    name, table, first, saved_a = generated(1)
    other, transitions, second, saved_b = generated(2)
    assert (name, table) == (other, transitions) and first != second
    edges(name, table)
    for answers, expected in (saved_a, saved_b):
        assert answers == expected
    print("Callback history checks passed")


if __name__ == "__main__":
    main()
