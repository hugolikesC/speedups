"""Independent chronological replay and boundary checks."""

from workload import cases, special


def replay(table, histories):
    out = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        out.append(state)
    return tuple(out)


def compare(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual


def check_rules(label, table):
    assert type(table) is tuple and len(table) == 16
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 256 and len(set(row)) == 128
        route, flag = divmod(event, 2)
        unit = 2 ** route
        for state in range(256):
            old = (state // unit) % 2
            assert row[state] == state + (flag - old) * unit
        for start in (0, 128):
            batch = tuple((s, bytes([event])) for s in range(start, start + 128))
            assert compare(label, table, batch) == tuple(row[start:start + 128])
            # Repeated writes leave every other route unchanged on the long path.
            compare(label, table, tuple((s, e * 17) for s, e in batch))


def check_edges(label, table):
    assert compare(label, table, ()) == ()
    for start in (0, 128):
        empty = tuple((s, b"") for s in range(start, start + 128))
        assert compare(label, table, empty) == tuple(range(start, start + 128))
    reports = bytes((0, 3, 4, 7, 8, 11, 12, 15))
    assert compare(label, table, ((0, reports * 3), (255, reports * 3))) == (170, 170)
    example = bytes((1, 6, 0, 3))
    assert compare(label, table, ((12, example),)) == (6,)
    for a in range(16):
        pairs = tuple((s, bytes((b, a)) * 9) for b in range(16) for s in (0, 85, 255))
        compare(label, table, pairs)
    cycle = bytes(range(16)) + bytes((0, 14))
    boundary = tuple((n, cycle[:n]) for n in (18, 16, 17, 0, 1, 15, 16))
    compare(label, table, boundary)
    compare(label, table, ((255, bytes(65535) + bytes((1,))), (0, bytes((15,)) * 65536)))


def main():
    saved = []
    prior = None
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
        label, payload = next(iter(batch.items()))
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        if prior is None:
            check_rules(label, table)
            check_edges(label, table)
        else:
            assert (label, table) == prior[:2] and histories != prior[2]
        prior = label, table, histories
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = partial = 0
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            state, events = pair
            assert type(state) is int and 0 <= state < 256
            assert type(events) is bytes and len(events) <= 65536
            assert all(0 <= event < 16 for event in events)
            total += len(events)
            partial += len({e // 2 for e in events}) < 8
        assert 32768 <= total <= 262144
        got = compare(label, table, histories)
        saved.append((got, replay(table, histories)))
        compare(label, table, histories[::-1])
        print(seed, len(histories), "histories,", total, "events,", partial, "with an unreported route")
    for answers, expected in saved:
        assert answers == expected
    print("All transitions, batches and saved replies passed.")


if __name__ == "__main__":
    main()
