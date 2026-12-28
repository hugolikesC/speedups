"""Check table semantics and exact ordered answers against chronological replay."""

from workload import cases, special


def reference(table, histories):
    output = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        output.append(state)
    return tuple(output)


def verify(name, table, histories):
    expected = reference(table, histories)
    actual = special(name, table, histories)
    assert type(actual) is tuple and len(actual) == len(histories)
    assert all(type(s) is int and 0 <= s < 256 for s in actual)
    assert actual == expected
    return actual, expected


def sample(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    name, = data
    assert type(name) is str and 1 <= len(name) <= 80 and name.isascii()
    assert all(ch.isalpha() or ch in " -" for ch in name)
    assert type(data[name]) is tuple
    table, histories = data[name]
    assert type(table) is tuple and len(table) == 16
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 256 and len(set(row)) == 64
        station, mode = divmod(code, 4)
        scale = 4 ** station
        for s, target in enumerate(row):
            assert target == s + (mode - (s // scale) % 4) * scale
    assert type(histories) is tuple and len(histories) == 64
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, events = pair
        assert type(initial) is int and 0 <= initial < 256
        assert type(events) is bytes and len(events) <= 65536
        assert all(code < 16 for code in events)
    starts = {s for s, _ in histories}
    assert len(starts) == 64 and {0, 1, 254, 255} <= starts
    sizes = [len(events) for _, events in histories]
    assert sum(n < 96 for n in sizes) == 16
    assert 32768 <= sum(sizes) <= 262144
    print("seed, histories, events, smallest, largest", seed, len(sizes),
          sum(sizes), min(sizes), max(sizes))
    return name, table, histories


def boundaries(name, table):
    verify(name, table, ())
    verify(name, table, tuple((s, b"") for s in range(256)))
    for s in range(256):
        singles = tuple((s, bytes((e,))) for e in range(16))
        verify(name, table, singles)

    example = ((255, bytes((1, 10, 4, 3))), (255, b"\x00"), (7, b""))
    assert verify(name, table, example)[0] == (227, 252, 7)
    tests = []
    for station in range(4):
        others = bytes(4 * i + 1 for i in range(4) if i != station)
        for length in (0, 1, 126, 127, 128, 129, 255):
            tail = (others * (1 + length // 3))[:length]
            tests.append((0, bytes((4 * station + 3,)) + tail))
            tests.append((255, tail))
    tests.extend(((254, b"\x0c" * 65536), (1, bytes(range(16)) * 4096)))
    verify(name, table, tuple(tests))


def main():
    name, table, first = sample(1)
    other, second_table, second = sample(2)
    assert (name, table) == (other, second_table) and first != second
    saved = [verify(name, table, batch) for batch in (first, second, first[::-1])]
    boundaries(name, table)
    assert all(answer == expected for answer, expected in saved)
    print("Full answers, boundaries, single transitions and saved replies passed.")


if __name__ == "__main__":
    main()
