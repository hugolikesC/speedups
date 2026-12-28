"""Check complete ordered results against chronological table replay."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    out = []
    for state, events in histories:
        for code in events:
            state = table[code][state]
        out.append(state)
    return tuple(out)


def verify(label, table, histories):
    want = replay(table, histories)
    got = special(label, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == want
    return got, want


def edges(label, table):
    states = range(217)
    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in states))
    for code, change in enumerate((-1, -2, -3, -4, -6, -12, 1, 2, 12, 24, 36, 48)):
        row = table[code]
        for state in states:
            balance = state - 72
            expected = max(-72, min(144, balance + change)) + 72
            assert row[state] == expected
        verify(label, table, tuple((s, bytes([code])) for s in states))

    # Exact contact, overshoot in either direction, a partially filled
    # backorder queue, and a long alternating sequence with no total drift.
    for log in ((11,)*4 + (9,), (11,)*5 + (3, 2), (5,)*20 + (10, 9),
                (10, 2, 8, 5, 11, 5, 6), (5, 8)*19):
        verify(label, table, tuple((s, bytes(log)) for s in states))
    verify(label, table, ((71, bytes((0, 6))*32768), (216, bytes((11,))*65536)))
    # Exhaust short mixed histories of receipts and orders at the bounds.
    for s in (0, 1, 72, 215, 216):
        verify(label, table, tuple((s, bytes(log)) for log in product((5, 8, 11), repeat=6)))


def main():
    held = []
    earlier = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        label, payload = next(iter(data.items()))
        assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple
        table, histories = payload
        assert type(table) is tuple and len(table) == 12
        assert all(type(row) is bytes and len(row) == 217 and max(row) < 217
                   and len(set(row)) > 1 for row in table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple
            initial, events = pair
            assert type(initial) is int and 0 <= initial < 217
            assert type(events) is bytes and len(events) <= 65536
            assert all(code < len(table) for code in events)
        volume = sum(len(events) for _, events in histories)
        assert 32768 <= volume <= 262144
        openings = {s for s, _ in histories}
        assert {0, 1, 72, 215, 216} <= openings
        if earlier:
            assert (label, table) == earlier[:2] and histories != earlier[2]
        held.append(verify(label, table, histories))
        print(seed, len(histories), volume, len(openings))
        earlier = label, table, histories
    edges(label, table)
    assert all(got == want for got, want in held)
    print("Ordered states, types, single transitions and saved answers agree.")


if __name__ == "__main__":
    main()
