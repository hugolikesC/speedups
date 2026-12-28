"""Compare every returned byte value with a chronological table walk."""

from workload import cases, special


def reference(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def compare(label, table, histories):
    expected = reference(table, histories)
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(value) is int for value in answer)
    assert answer == expected, (answer, expected)
    return answer, expected


def check_edges(label, table):
    compare(label, table, ())
    compare(label, table, tuple((s, b"") for s in range(256)))
    for e, row in enumerate(table):
        assert type(row) is bytes and len(row) == 256
        assert row[0] != row[-1]
        for s, value in enumerate(row):
            whole, odd = divmod(s + e, 2)
            assert value == whole + odd
        one = bytes((e,))
        compare(label, table, tuple((s, one) for s in range(256)))

    for length in (7, 8, 9, 10, 31, 256):
        for pattern in (b"\0", b"\xff", b"\x7f", b"\0\xff", b"\x08\x03\xf0"):
            events = (pattern * length)[:length]
            compare(label, table, tuple((s, events) for s in range(256)))
    # Half-up rounding can preserve an initial difference forever.
    plateau = b"\x7f" * 65536
    pair, _ = compare(label, table, ((127, plateau), (128, plateau)))
    assert pair == (127, 128)
    mixed = ((9, b"\x0a\x05"), (255, b""), (0, plateau), (9, b"\x0a\x05"))
    answer, _ = compare(label, table, mixed)
    assert answer == (8, 255, 127, 8)


def main():
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1
        label, payload = next(iter(jobs.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(table) is tuple and len(table) == 256
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            s, events = pair
            assert type(s) is int and 0 <= s < 256
            assert type(events) is bytes and len(events) <= 65536
        starts = {s for s, _ in histories}
        assert len(starts) == 128 and {0, 1, 254, 255} <= starts
        lengths = [len(events) for _, events in histories]
        assert 32768 <= sum(lengths) <= 262144
        saved.append(compare(label, table, histories))
        compare(label, table, histories[::-1])
        assert cases(seed) == jobs
        if seed == 1:
            first_label, first_table, first_histories = label, table, histories
            check_edges(label, table)
        else:
            assert (label, table) == (first_label, first_table)
            assert histories != first_histories
        print(seed, len(histories), sum(lengths), min(lengths), max(lengths))
    assert all(answer == expected for answer, expected in saved)
    print("All ordered and type checks passed.")


if __name__ == "__main__":
    main()
