"""Independent transition, replay and boundary checks."""

from workload import cases, special


def nearest(numerator, denominator):
    whole, remainder = divmod(numerator, denominator)
    return whole + (2 * remainder >= denominator)


def check_table(table):
    assert type(table) is tuple and len(table) == 256
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 256
        interval, reading = divmod(code, 64)
        weight = 2 ** (interval + 1)
        level = nearest(reading * 255, 63)
        expected = tuple(nearest(state + (weight - 1) * level, weight)
                         for state in range(256))
        assert tuple(row) == expected
        assert row[0] < row[-1] and all(a <= b for a, b in zip(row, row[1:]))


def replay(table, batch):
    out = []
    for state, events in batch:
        for event in events:
            state = table[event][state]
        out.append(state)
    return tuple(out)


def compare(label, table, batch):
    expected = replay(table, batch)
    result = special(label, table, batch)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    return result, expected


def sample(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    label, payload = next(iter(data.items()))
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(payload) is tuple and len(payload) == 2
    table, batch = payload
    assert type(batch) is tuple and len(batch) == 66
    starts = set()
    total = 0
    for item in batch:
        assert type(item) is tuple and len(item) == 2
        start, events = item
        assert type(start) is int and 0 <= start < 256
        assert type(events) is bytes and 512 <= len(events) <= 2048
        total += len(events)
        starts.add(start)
    assert len(starts) == len(batch) and {0, 1, 254, 255} <= starts
    assert 32768 <= total <= 262144
    assert {e >> 6 for _, events in batch for e in events} == {0, 1, 2, 3}
    print("seed", seed, "histories", len(batch), "events", total)
    return label, table, batch


def check():
    label, table, a = sample(1)
    other, second, b = sample(2)
    assert label == other and table == second and a != b
    check_table(table)
    saved = [compare(label, table, batch) for batch in (a, b, a[::-1], ())]
    compare(label, table, tuple((s, b"") for s in range(256)))
    for code in range(256):
        one = bytes((code,))
        compare(label, table, tuple((s, one) for s in range(256)))

    dark = bytes(4096)
    ties = ((0, dark), (255, dark), (0, bytes((255,)) + dark), (0, dark))
    assert compare(label, table, ties)[0] == (0, 1, 1, 0)
    assert compare(label, table, ((200, bytes((0, 127))),))[0] == (216,)
    for n in (7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, 129):
        for stream in (bytes(n), bytes([255]) * n,
                       bytes((i * 53 + 7) % 256 for i in range(n))):
            compare(label, table, tuple((s, stream) for s in range(256)))
    assert all(old == expected for old, expected in saved)


if __name__ == "__main__":
    check()
    print("ok")
