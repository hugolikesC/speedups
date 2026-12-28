"""Verify the event model and compare the specialist with direct replay."""

from workload import cases, special


def reference(table, histories):
    results = []
    for start, events in histories:
        value = start
        for code in events:
            value = table[code][value]
        results.append(value)
    return tuple(results)


def compare(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    label, = jobs
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    assert type(jobs[label]) is tuple
    table, histories = jobs[label]
    assert type(table) is tuple and len(table) == 16
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 181
        for state, actual in enumerate(row):
            size = code % 8 + 1
            expected = min(state + size, 180) if code < 8 else max(state - size, 0)
            assert actual == expected
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, data = pair
        assert type(initial) is int and 0 <= initial < 181
        assert type(data) is bytes and len(data) <= 65536 and max(data, default=0) < 16
    total = sum(len(data) for _, data in histories)
    assert 32768 <= total <= 262144
    print("Seed", seed, "histories", len(histories), "event bytes", total)
    return label, table, histories


def edges(label, table):
    compare(label, table, ())
    compare(label, table, tuple((s, b"") for s in range(181)))
    compare(label, table, tuple((s, bytes((e,))) for s in range(181) for e in range(16)))
    compare(label, table, tuple((s, bytes((a, b))) for s in (0, 90, 180)
                                for a in range(16) for b in range(16)))
    for n in (1, 7, 8, 9, 15, 16, 17, 63, 181):
        up, down = bytes(n), b"\x08" * n
        compare(label, table, tuple((s, program) for s in range(181)
                                    for program in (up, down, up + down, down + up)))
    mixed = b"\x00" * 7 + b"\x08" + b"\x00" * 9 + bytes(range(16)) + b"\x08" * 17
    compare(label, table, ((176, mixed), (4, mixed[::-1]), (176, mixed), (11, b"")))


def main():
    label, table, first = generated(1)
    saved, expected = compare(label, table, first)
    other, second_table, second = generated(2)
    assert label == other and table == second_table and first != second
    compare(other, second_table, second)
    edges(label, table)
    reverse, _ = compare(label, table, first[::-1])
    assert reverse == expected[::-1] and saved == expected
    print("OK")


if __name__ == "__main__":
    main()
