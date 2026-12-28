"""Replay with table lookups and check the packing rule independently."""

from itertools import product

from workload import cases, special


def replay(table, start, events):
    state = start
    for code in events:
        state = table[code][state]
    return state


def loose_stock(start, events):
    balance = start
    for code in events:
        balance += (-1, -6, 1, 24)[code]
    if balance < 0:
        balance += 24 * ((-balance + 23) // 24)
    return balance - 24 * (balance // 24)


def verify(label, table, batch):
    expected = tuple(replay(table, start, events) for start, events in batch)
    result = special(label, table, batch)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    assert result == tuple(loose_stock(s, e) for s, e in batch)
    return result, expected


def main():
    saved = []
    first = cases(1)
    second = cases(2)
    assert type(first) is type(second) is dict and len(first) == 1
    assert tuple(first) == tuple(second)
    label = next(iter(first))
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 80 and all(c.isalpha() or c in " -" for c in label)
    table, batch = first[label]
    assert table == second[label][0] and batch != second[label][1]
    for seed, jobs in ((1, first), (2, second)):
        assert jobs == cases(seed)
        assert type(jobs[label]) is tuple
        t, records = jobs[label]
        assert type(t) is tuple and len(t) == 4
        for row in t:
            assert type(row) is bytes and sorted(row) == list(range(24))
        assert type(records) is tuple and 8 <= len(records) <= 128
        for record in records:
            start, events = record
            assert type(record) is tuple and type(start) is int and 0 <= start < 24
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 4 for e in events)
        total = sum(len(e) for _, e in records)
        assert 32768 <= total <= 262144
        saved.append(verify(label, t, records))
        print(seed, len(records), total)

    verify(label, table, ())
    for length in range(5):
        for codes in product(range(4), repeat=length):
            events = bytes(codes)
            batch = tuple((s, events) for s in range(24))
            answers, _ = verify(label, table, batch)
            assert len(set(answers)) == 24
    sample = ((2, bytes((1, 0, 3, 2))), (0, b""), (23, bytes((2,))),
              (0, bytes((0,))), (2, bytes((1, 0, 3, 2))))
    assert verify(label, table, sample)[0] == (20, 0, 0, 23, 20)
    verify(label, table, ((5, bytes((1, 3, 0, 2)) * 16384),))
    assert all(actual == expected for actual, expected in saved)
    print("Passed generation, exact replay, distinct states and saved replies.")


if __name__ == "__main__":
    main()
