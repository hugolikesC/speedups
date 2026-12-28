"""Exact replay and input checks for the chat desk workload."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def compare(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(s) is int for s in actual)
    assert actual == expected
    return actual, expected


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1
    (label, job), = jobs.items()
    assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(job) is tuple
    table, histories = job
    assert type(table) is tuple and len(table) == 8
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 16 and max(row) < 16
        for state, successor in enumerate(row):
            flags = list(f"{state:04b}")
            flags[3 - event // 2] = "0" if event % 2 else "1"
            assert successor == int("".join(flags), 2)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for item in histories:
        assert type(item) is tuple
        start, events = item
        assert type(start) is int and 0 <= start < 16
        assert type(events) is bytes and len(events) <= 65536
        assert all(c < len(table) for c in events)
    total = sum(len(events) for _, events in histories)
    assert 32768 <= total <= 262144
    for lo, hi in ((0, 8), (80, 240), (1600, 3400)):
        assert sum(lo <= len(events) <= hi for _, events in histories) == 32
    print(seed, len(histories), "histories", total, "events",
          sum(s == 0 for s, _ in histories), "ready and empty at start")
    return label, table, histories


def main():
    label, table, first = generated(1)
    saved = [compare(label, table, first)]
    other, second_table, second = generated(2)
    assert (label, table) == (other, second_table) and first != second
    saved.append(compare(other, second_table, second))
    compare(label, table, first[::-1])
    compare(label, table, ())
    compare(label, table, tuple((s, b"") for s in range(16)))
    compare(label, table, tuple((s, bytes([e])) for s in range(16) for e in range(8)))

    # Force both evaluation paths with redundant writes and missing indicators.
    for n in (31, 32, 33):
        batch = tuple((s, bytes([a]) * (n - 1) + bytes([b]))
                      for s, a, b in product(range(16), range(8), range(8)))
        compare(label, table, batch)
    compare(label, table, ((15, bytes([1]) + bytes(65534) + bytes([7])),
                           (8, bytes(range(8)) * 8), (3, bytes([5]) * 300)))
    assert cases(1) == {label: (table, first)}
    assert cases(2) == {label: (table, second)}
    assert all(got == expected for got, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
