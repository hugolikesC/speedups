"""Check the carton line by chronological table replay. Run python3 -B check.py."""

from itertools import product

import workload


def reference(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def verify(label, table, histories):
    expected = reference(table, histories)
    got = workload.special(label, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected
    return got, expected


def check_table(table):
    # Independent list of feeder and sealer changes in event order.
    movements = ((0, -2), (-1, -1), (-2, 0),
                 (1, -1), (0, 0), (-1, 1),
                 (2, 0), (1, 1), (0, 2))
    assert type(table) is tuple and len(table) == 9
    for row, (df, ds) in zip(table, movements):
        assert type(row) is bytes and len(row) == 81 and max(row) < 81
        assert len(set(row)) > 1
        for state, value in enumerate(row):
            f, s = divmod(state, 9)
            assert divmod(value, 9) == (max(0, min(f+df, 8)), max(0, min(s+ds, 8)))


def check_maps(label, table):
    # Build distinct single-tier functions by prepending every possible move.
    # Keep separate witnesses because a two-tier jump affects only one machine.
    identity = tuple(range(9))
    seen = {identity}
    pending = [(identity, b"", b"")]
    changes = ((-2, 2, 0), (-1, 1, 1), (0, 4, 4), (1, 7, 7), (2, 6, 8))
    while pending:
        suffix, feed, seal = pending.pop()
        for delta, f, s in changes:
            mapping = tuple(suffix[max(0, min(x+delta, 8))] for x in range(9))
            left, right = bytes([f])+feed, bytes([s])+seal
            batch = tuple((10*x, events) for events in (left, right) for x in range(9))
            values, _ = verify(label, table, batch)
            assert tuple(y//9 for y in values[:9]) == mapping
            assert tuple(y%9 for y in values[9:]) == mapping
            if mapping not in seen:
                seen.add(mapping)
                pending.append((mapping, left, right))
    print(len(seen), "distinct single-machine maps and all five extensions passed")


def check_edges(label, table):
    assert verify(label, table, ())[0] == ()
    cases = 0
    for length in range(4):
        for codes in product(range(9), repeat=length):
            events = bytes(codes)
            batch = tuple((state, events) for state in range(81))
            verify(label, table, batch)
            cases += len(batch)

    # A two-tier correction can cross a whole suffix range in one step.
    # Confirm the result clips to the previous endpoint, including on overshoot.
    examples = ((0, bytes([7])*8), (80, bytes([1])*8),
                (0, bytes([6, 6, 6, 6, 1])), (80, bytes([2, 2, 2, 2, 7])),
                (0, bytes([8, 8, 8, 8, 3])), (21, bytes([6, 6, 6, 6, 1])))
    assert verify(label, table, examples)[0] == (80, 0, 63, 17, 16, 65)
    long = ((63, bytes([4])*65536), (0, bytes([1, 7])*32768),
            (80, bytes([1, 7])*32768), (21, bytes([6])*65536))
    assert verify(label, table, long)[0] == (63, 10, 80, 75)
    print(cases, "short histories plus empty batch, saturation and long cases passed")


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    previous = None
    saved = []
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and len(jobs) == 1
        label, pair = next(iter(jobs.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(ch.isalpha() or ch in " -" for ch in label)
        assert type(pair) is tuple and len(pair) == 2
        table, histories = pair
        check_table(table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for item in histories:
            assert type(item) is tuple and len(item) == 2
            start, events = item
            assert type(start) is int and 0 <= start < 81
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 9 for e in events)
        size = sum(len(events) for _, events in histories)
        assert 32768 <= size <= 262144
        saved.append(verify(label, table, histories))
        assert verify(label, table, histories[::-1])[0] == saved[-1][0][::-1]
        assert jobs == workload.cases(seed)
        if previous is not None:
            assert (label, table) == previous[:2] and histories != previous[2]
        previous = label, table, histories
        print(seed, len(histories), "shifts", size, "events")
    check_edges(label, table)
    check_maps(label, table)
    assert all(answer == expected for answer, expected in saved)
    print("All table entries, types, ordered results and saved replies agree.")


if __name__ == "__main__":
    main()
