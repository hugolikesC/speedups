"""Compare both implementations with a chronological integer meter."""

from itertools import product

from workload import cases, special


def reference(start, samples):
    charge = start
    for mode in samples:
        if mode == 1:
            charge = max(0, charge - 1)
        elif mode == 2:
            charge = max(0, charge - 2)
        elif mode == 3:
            charge = min(120, charge + 3)
        elif mode == 4:
            charge = min(120, charge + 5)
        else:
            assert mode == 0
    return charge


def forward(table, start, events):
    for code in events:
        start = table[code][start]
    return start


def compare(label, table, histories):
    expected = tuple(reference(s, events) for s, events in histories)
    actual = special(label, table, histories)
    replay = tuple(forward(table, s, events) for s, events in histories)
    for result in (actual, replay):
        assert type(result) is tuple and len(result) == len(histories)
        assert all(type(v) is int and 0 <= v <= 120 for v in result)
        assert result == expected
    return actual, expected


def check():
    saved = []
    inputs = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1
        label, = batch
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
        assert type(batch[label]) is tuple
        table, histories = batch[label]
        assert type(table) is tuple and len(table) == 5
        for row in table:
            assert type(row) is bytes and len(row) == 121
            assert max(row) < 121 and len(set(row)) > 1
        assert type(histories) is tuple and len(histories) == 32
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            initial, samples = pair
            assert type(initial) is int and 0 <= initial <= 120
            assert type(samples) is bytes and len(samples) <= 65536
            assert all(c < 5 for c in samples)
        size = sum(len(events) for _, events in histories)
        assert 32768 <= size <= 262144
        saved.append(compare(label, table, histories))
        assert batch == cases(seed)
        inputs.append((label, table, histories))
    assert inputs[0][:2] == inputs[1][:2] and inputs[0][2] != inputs[1][2]

    compare(label, table, ())
    starts = range(121)
    compare(label, table, tuple((s, b"") for s in starts))
    for code in range(5):
        compare(label, table, tuple((s, bytes([code])) for s in starts))
    for length in (2, 3, 4):
        traces = tuple(bytes(t) for t in product(range(5), repeat=length))
        for start in (0, 1, 59, 117, 120):
            compare(label, table, tuple((start, t) for t in traces))

    drain = bytes([2]) * 60
    fill = bytes([4]) * 24
    idle = bytes(65536)
    mixed = bytes([2, 2, 1, 4]) * 512
    tricky = ((49, fill + drain), (49, drain + fill), (42, idle),
              (0, fill + bytes([1]) * 7), (120, drain + bytes([3]) * 14),
              (0, mixed), (120, mixed), (49, fill + drain))
    actual, _ = compare(label, table, tricky)
    assert actual[:5] == (0, 120, 42, 113, 42)
    for s in starts:
        compare(label, table, ((s, bytes([1]) + fill + bytes([2, 2])),
                               (s, bytes([2]) * 59 + bytes([1, 3, 0, 1])),
                               (s, bytes([1]) * 119 + bytes([2, 4]))))
    assert all(result == expected for result, expected in saved)


if __name__ == "__main__":
    check()
    print("ok")
