"""Compare full replies with chronological table iteration and a display model."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    results = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        results.append(state)
    return tuple(results)


def display(initial, events):
    high, live = divmod(initial, 5)
    pending = None if high == 0 else high - 1
    for event in events:
        if event == 5:
            pending = live
        elif event == 6:
            pending = None
        else:
            live = event
    return live if pending is None else live + 5 * (pending + 1)


def verify(name, table, histories):
    wanted = replay(table, histories)
    assert wanted == tuple(display(s, e) for s, e in histories)
    got = special(name, table, histories)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == wanted
    return got, wanted


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        name, = jobs
        assert type(name) is str and 1 <= len(name) <= 80
        assert name.isascii() and all(c.isalpha() or c in ' -' for c in name)
        assert type(jobs[name]) is tuple
        table, histories = jobs[name]
        assert type(table) is tuple and len(table) == 7
        assert all(type(row) is bytes and len(row) == 30 and max(row) < 30 for row in table)
        assert all(len(set(row)) > 1 for row in table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple
            initial, events = pair
            assert type(initial) is int and 0 <= initial < 30
            assert type(events) is bytes and len(events) <= 65536 and max(events, default=0) < 7
        volume = sum(len(events) for _, events in histories)
        assert 32768 <= volume <= 262144
        if previous is not None:
            assert previous[:2] == (name, table) and previous[2] != histories
        previous = name, table, histories
        saved.append(verify(name, table, histories))
        verify(name, table, histories[::-1])
        print('seed', seed, 'histories', len(histories), 'event bytes', volume)

    verify(name, table, ())
    for initial in range(30):
        for length in range(4):
            histories = tuple((initial, bytes(word)) for word in product(range(7), repeat=length))
            verify(name, table, histories)
    verify(name, table, ((12, bytes((3, 5, 4, 1))), (29, b''), (0, bytes((5, 6)) * 2048),
                         (8, bytes((2, 4, 0, 1)) * 1024), (12, bytes((3, 5, 4, 1))),
                         (23, bytes((6, 5)) * 2048)))
    assert special(name, table, ((12, bytes((3, 5, 4, 1))),)) == (21,)
    assert all(answer == original for answer, original in saved)
    print('All transitions, short histories, edge cases and saved replies passed.')


if __name__ == '__main__':
    main()
