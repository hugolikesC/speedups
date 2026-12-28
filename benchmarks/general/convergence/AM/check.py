"""Compare parity counts with ordered replay of every handover."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    result = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def compare(label, table, histories):
    want = replay(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and result == want
    assert all(type(x) is int and 0 <= x < 16 for x in result)
    return result, want


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    saved = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        (label, pair), = data.items()
        assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(pair) is tuple and len(pair) == 2
        table, histories = pair
        assert type(table) is tuple and len(table) == 4
        for trolley, row in enumerate(table):
            assert type(row) is bytes and sorted(row) == list(range(16))
            for state, next_state in enumerate(row):
                before = {i for i in range(4) if state & (1 << i)}
                after = before.symmetric_difference({trolley})
                assert next_state == sum(1 << i for i in after)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = 0
        for item in histories:
            assert type(item) is tuple and len(item) == 2
            state, events = item
            assert type(state) is int and 0 <= state < 16
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 4 for e in events)
            total += len(events)
        assert 32768 <= total <= 262144
        if seed == 1:
            first = label, table, histories
        else:
            assert (label, table) == first[:2] and histories != first[2]
        saved.append(compare(label, table, histories))
        compare(label, table, histories[::-1])
        print(seed, len(histories), "counters,", total, "handovers")

    compare(label, table, ())
    for size in range(5):
        for word in product(range(4), repeat=size):
            events = bytes(word)
            batch = tuple((s, events) for s in range(16))
            answers, _ = compare(label, table, batch)
            assert len(set(answers)) == 16

    example = (2, bytes((1, 0, 2, 0, 3)))
    batch = (example, (15, b""), (0, b"\x03"*65535), example, (6, b"\x00"*65536))
    assert compare(label, table, batch)[0] == (12, 15, 8, 12, 6)
    assert all(result == want for result, want in saved)
    print("All chronological replay checks passed.")


if __name__ == "__main__":
    main()
