"""Verify every result by replaying the supplied transitions in order."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    results = []
    for state, sides in histories:
        for event in sides:
            state = table[event][state]
        results.append(state)
    return tuple(results)


def compare(label, table, histories):
    expected = reference(table, histories)
    got = special(label, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected
    return got, expected


def edges(label, table):
    assert compare(label, table, ())[0] == ()
    sample = ((97, b'\x01\x00'), (99, b'\x00'), (95, b'\x01'),
              (0, b''), (97, b''), (97, b'\x01\x00'))
    assert compare(label, table, sample)[0] == (3, 0, 0, 0, 97, 3)
    # Includes both single transitions and empty histories from every state.
    for width in range(7):
        for seq in product((0, 1), repeat=width):
            batch = tuple((s, bytes(seq)) for s in range(100))
            out, _ = compare(label, table, batch)
            assert sorted(out) == list(range(100))
    long_runs = ((42, bytes(65536)), (11, b'\x01' * 65536),
                 (99, b'\x01\x00' * 32768))
    compare(label, table, long_runs)


def main():
    previous = None
    saved = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and cases(seed) == data
        label, payload = next(iter(data.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(part.isalpha() for part in label.split('-'))
        table, batch = payload
        assert type(payload) is type(table) is type(batch) is tuple
        assert len(table) == 2 and 8 <= len(batch) <= 128
        for transition, cost in zip(table, (1, 5)):
            assert type(transition) is bytes and len(transition) == 100
            assert sorted(transition) == list(range(100))
            for start, end in enumerate(transition):
                assert end == (start + cost) % 100
        total = 0
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            start, events = pair
            assert type(start) is int and 0 <= start < 100
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < len(table) for e in events)
            total += len(events)
        assert 32768 <= total <= 262144
        if previous is None:
            edges(label, table)
        else:
            assert (label, table) == previous[:2] and batch != previous[2]
        previous = label, table, batch
        saved.append(compare(label, table, batch))
        print('Seed', seed, len(batch), 'histories,', total, 'events')
    assert all(got == expected for got, expected in saved)
    print('All quota checks passed.')


if __name__ == '__main__':
    main()
