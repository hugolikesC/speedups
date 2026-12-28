"""Run with assertions enabled to check every transition and the full jobs."""

from itertools import product

from workload import cases, special


def direct(table, histories):
    out = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        out.append(state)
    return tuple(out)


def typeset(initial, events):
    # Count whole faces independently, reducing to front or back only at the end.
    face, row = divmod(initial, 48)
    for event in events:
        if event == 5:
            if row:
                face += 1
                row = 0
            continue
        height = (1, 2, 3, 4, 3)[event]
        required = height + (event == 4 and row != 0)
        if required > 48 - row:
            face += 1
            row = height
        else:
            row += required
        if row == 48:
            face += 1
            row = 0
    return 48 * (face % 2) + row


def verify(label, table, histories):
    want = direct(table, histories)
    assert want == tuple(typeset(s, events) for s, events in histories)
    got = special(label, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == want
    return got, want


def edges(label, table):
    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(96)))
    verify(label, table, tuple((s, bytes([e])) for s in range(96) for e in range(6)))
    assert verify(label, table, (
        (46, bytes([0, 1, 0])), (44, bytes([4])), (45, bytes([4])),
        (48, bytes([5])), (95, bytes([0])), (95, bytes([5, 5]))))[0] == (
            51, 48, 51, 48, 0, 0)
    # Both sides of the density cutoff, consecutive blocks and trailing rows.
    for zeros in (0, 1, 2, 3, 4, 47, 48, 49, 95, 96, 97):
        run = bytes(zeros)
        verify(label, table, tuple(
            (s, run + bytes([a, b]) + run + bytes([c]) + run)
            for s, a, b, c in product((0, 44, 95), range(6), range(6), range(6))))
    verify(label, table, ((17, bytes(65536)), (0, b"\x05" * 64),
                          (93, bytes(65530) + bytes(range(6)))))


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        sample = cases(seed)
        assert type(sample) is dict and len(sample) == 1 and sample == cases(seed)
        label, = sample
        assert type(label) is str and label == "Duplex parts catalog pagination"
        pair = sample[label]
        assert type(pair) is tuple and len(pair) == 2
        table, histories = pair
        assert type(table) is tuple and len(table) == 6
        for column in table:
            assert type(column) is bytes and len(column) == 96 and max(column) < 96
            assert len(set(column)) > 1
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for item in histories:
            assert type(item) is tuple and len(item) == 2
            s, events = item
            assert type(s) is int and 0 <= s < 96
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 6 for e in events)
        total = sum(len(events) for _, events in histories)
        assert 32768 <= total <= 262144
        if previous is not None:
            assert previous[0] == table and previous[1] != histories
        previous = pair
        saved.append(verify(label, table, histories))
        verify(label, table, histories[::-1])
        print(seed, len(histories), "histories", total, "events")
    edges(label, table)
    assert all(got == want for got, want in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
