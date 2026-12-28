"""Check primitive transitions and compare complete ordered clock replays."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    out = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        out.append(state)
    return tuple(out)


def check(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def edges(label, table):
    check(label, table, ())
    for s in range(241):
        running = s > 120
        left = s - 120 if running else s
        tick = s if not running else (0 if left == 1 else 120 + left - 1)
        play = left + 120 if left else 0
        plus = s + 1 if 0 < s < 120 else s
        minus = s - 1 if 0 < s <= 120 else s
        transitions = (tick, play, left, 120, 60, plus, minus)
        assert tuple(row[s] for row in table) == transitions
        single = tuple((s, bytes([e])) for e in range(7))
        check(label, table, ((s, b''),) + single)

    for initial in (0, 1, 60, 120, 121, 180, 240):
        short = tuple((initial, bytes(word)) for word in product(range(7), repeat=3))
        check(label, table, short)

    tails = tuple((s, bytes(n)) for s in (0, 120, 121, 180, 240)
                  for n in (0, 1, 59, 60, 61, 119, 120, 121))
    check(label, table, tails + (
        (213, bytes([2, 3, 1]) + bytes(25)),
        (180, bytes([4, 1]) + bytes(12) + bytes([2, 6, 1]) + bytes(5)),
        (240, bytes(65536)),
        (1, bytes([6, 5, 1, 2, 5, 1])),
        (0, bytes([4, 3, 1, 4, 1, 0, 2, 5])),
    ))


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        label, payload = next(iter(jobs.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in ' -' for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(table) is tuple and len(table) == 7
        assert all(type(row) is bytes and len(row) == 241 and max(row) < 241
                   for row in table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = 0
        for item in histories:
            assert type(item) is tuple and len(item) == 2
            initial, events = item
            assert type(initial) is int and 0 <= initial < 241
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 7 for e in events)
            total += len(events)
        assert 32768 <= total <= 262144
        if previous is not None:
            assert previous[:2] == (label, table) and previous[2] != histories
        previous = label, table, histories
        saved.append(check(label, table, histories))
        check(label, table, histories[::-1])
    edges(label, table)
    for actual, expected in saved:
        assert actual == expected
    print('All checks passed')


if __name__ == '__main__':
    main()
