"""Run with python3 -B check.py."""
from itertools import product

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
    assert type(actual) is tuple and all(type(state) is int for state in actual)
    assert actual == expected
    return actual, expected


def check_table(table):
    assert type(table) is tuple and len(table) == 3
    assert all(type(row) is bytes and len(row) == 201 for row in table)
    for state in range(201):
        assert table[0][state] == (state - 1 if state else 0)
        assert table[1][state] == (state - 2 if state >= 2 else state)
        assert table[2][state] == 200


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    name, payload = next(iter(jobs.items()))
    assert type(name) is str and 1 <= len(name) <= 80
    assert all(c.isascii() and (c.isalpha() or c in " -") for c in name)
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    check_table(table)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    size = resets = 0
    for record in histories:
        assert type(record) is tuple and len(record) == 2
        initial, events = record
        assert type(initial) is int and 0 <= initial <= 200
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < 3 for event in events)
        size += len(events)
        resets += events.count(2)
    assert 32768 <= size <= 262144
    print("seed", seed, "histories", len(histories), "events", size, "renewals", resets)
    return name, table, histories


def edge_cases():
    for initial in range(201):
        yield initial, b""
        for code in range(3):
            yield initial, bytes((code,))
        # Reach the boundary using only one format, then change formats.
        for pages in (max(0, initial - 1), initial, initial + 1):
            yield initial, bytes(pages)
            yield initial, b"\1" * pages
            yield initial, b"\1" * pages + b"\0\1"
        for pages in (initial // 2, initial // 2 + 1):
            wide = b"\1" * pages
            yield initial, wide
            yield initial, wide + b"\0"
            yield initial, b"\0" + wide
        yield initial, bytes(max(0, initial - 1)) + b"\1" * 240
        yield initial, b"\2\2" + bytes(199) + b"\1\1"
        yield initial, b"\2" + b"\1" * 100 + b"\2"

    # Every starting balance that can be depleted by seven requests,
    # plus the maximum balance. Include resets at arbitrary positions.
    for n in range(8):
        for word in product(range(3), repeat=n):
            for initial in (*range(15), 200):
                yield initial, bytes(word)
    yield 199, b"\1" * 65536
    yield 51, b"\1" * 65535 + b"\2"
    yield 0, b"\2" + bytes(199) + b"\1" * (65536 - 200)


def main():
    name, table, histories = generated(1)
    name2, table2, histories2 = generated(2)
    assert name == name2 and table == table2 and histories != histories2
    saved = [verify(name, table, group) for group in (histories, histories2)]
    for group in (histories, histories2):
        verify(name, table, group[::-1])
    assert verify(name, table, ())[0] == ()
    example = ((2, b"\0\1\1"), (2, b"\1\1\0"), (2, b"\1\2\0"))
    assert verify(name, table, example)[0] == (1, 0, 199)

    count = 0
    batch = []
    for pair in edge_cases():
        batch.append(pair)
        count += 1
        if len(batch) == 128:
            verify(name, table, tuple(batch))
            batch.clear()
    verify(name, table, tuple(batch))
    assert all(actual == expected for actual, expected in saved)
    print(count, "boundary and exhaustive cases verified, saved replies intact")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for verification.")
    main()
