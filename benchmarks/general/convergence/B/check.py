"""Check the application table, the generated months and arbitrary short histories."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def compare(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(state) is int for state in actual)
    assert actual == expected, (actual, expected)
    return actual


def validate(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    label, = data
    assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
    assert all(x.isalpha() or x in " -" for x in label)
    pair = data[label]
    assert type(pair) is tuple and len(pair) == 2
    table, histories = pair
    assert type(table) is tuple and len(table) == 131
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 129
        for state, value in enumerate(row):
            if code == 0:
                assert value == (state - 1 if state else 0)
            elif code == 1:
                assert value == (state + 1 if state < 128 else 128)
            else:
                assert value == code - 2
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for history in histories:
        assert type(history) is tuple and len(history) == 2
        initial, events = history
        assert type(initial) is int and 0 <= initial < 129
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < len(table) for event in events)
        total += len(events)
    assert 32768 <= total <= 262144
    return label, table, histories


def main():
    label, table, first = validate(1)
    saved = compare(label, table, first)
    other_label, other_table, second = validate(2)
    assert other_label == label and other_table == table and second != first
    compare(label, table, second)
    compare(label, table, ())
    compare(label, table, tuple((s, b"") for s in range(129)))
    for code in range(131):
        compare(label, table, tuple((s, bytes([code])) for s in range(129)))

    # The same counts in opposite orders can end one unit apart.
    edges = ((0, b"\x00\x01"), (0, b"\x01\x00"), (128, b"\x01\x00"),
             (128, b"\x00\x01"), (34, bytes([0, 0, 0, 32, 1, 1, 1])),
             (90, bytes([2, 130, 0, 17])), (0, b"\x00\x01"))
    assert compare(label, table, edges) == (1, 0, 127, 128, 33, 15, 1)

    # Include every short interleaving of both scan types and three counts.
    for n in range(1, 5):
        words = tuple(bytes(p) for p in product((0, 1, 2, 34, 130), repeat=n))
        for state in (0, 1, 32, 64, 127, 128):
            compare(label, table, tuple((state, w) for w in words))

    # For every full first block and count, put all receipts first or last.
    for state in range(129):
        size = 16 + min(state, 128 - state)
        runs = tuple(bytes(size - r) + b"\x01" * r for r in range(size + 1))
        compare(label, table, tuple((state, word) for w in runs for word in (w, w[::-1])))

    # Force both saturation directions, crossings of chunk boundaries and
    # counts followed by a partial or complete chunk.
    for n in (15, 16, 17, 47, 48, 49, 79, 80, 81, 159, 160, 161, 257):
        patterns = (bytes(n), b"\x01" * n, (b"\x00\x01" * n)[:n],
                    (b"\x01" * 17 + b"\x00" * 16) * (n // 33) + bytes(n % 33))
        for scan in patterns:
            compare(label, table, tuple((s, scan) for s in range(129)))
            compare(label, table, tuple((13, b"\x00\x01" + bytes([s + 2]) + scan)
                                        for s in range(129)))

    long_run = b"\x01" * 32768 + bytes(32768)
    assert compare(label, table, ((0, long_run), (0, long_run[::-1]))) == (0, 128)
    assert saved == reference(table, first)
    assert compare(label, table, first[::-1]) == saved[::-1]
    print("Passed seeds 1 and 2, all 16,899 transitions, empty and mixed histories,")
    print("clipping, audit and chunk boundaries, duplicates and saved answers.")


if __name__ == "__main__":
    main()
