"""Check the supplied transition table, a two-slot clock and the manual replay."""
from itertools import product

import workload


def replay(table, histories):
    out = []
    for state, events in histories:
        for action in events:
            state = table[action][state]
        out.append(state)
    return tuple(out)


def slots(initial, events):
    # Model an actual running slot and an independent waiting slot.
    if initial > 120:
        running, waiting = initial - 120, True
    else:
        running, waiting = initial, False
    for event in events:
        if event == 0:
            if running:
                running -= 1
        elif event == 1:
            if running:
                waiting = True
            else:
                running = 120
        elif event == 2:
            running = 0
        else:
            raise ValueError(event)
        if not running and waiting:
            running, waiting = 120, False
    return running + 120 * waiting


def compare(label, table, histories):
    expected = tuple(slots(s, log) for s, log in histories)
    actual = workload.special(label, table, histories)
    assert type(actual) is tuple and all(type(v) is int for v in actual)
    assert actual == replay(table, histories) == expected
    return actual


def edges(label, table):
    assert compare(label, table, ()) == ()
    for start in range(241):
        trials = ((start, b""),) + tuple((start, bytes([i])) for i in range(3))
        assert compare(label, table, trials)[0] == start
    for start in (0, 1, 119, 120, 121, 239, 240):
        for length in range(2, 5):
            compare(label, table, tuple((start, bytes(s)) for s in product(range(3), repeat=length)))

    cases = (
        (120, b"\x01" + bytes(239)), (120, b"\x01" + bytes(240)),
        (240, bytes(239)), (240, bytes(240)), (240, bytes(241)),
        (171, bytes([2, 1, 0, 0, 2])), (120, bytes([1, 2])),
        (240, bytes([1, 1, 2, 2])), (30, b"\x01" * 600),
        (30, b"\x02" * 600), (40, bytes([1, 2, 1]) * 185),
        (240, bytes(239) + bytes([2, 1]) + bytes(3)),
        (58, (b"\x01" + bytes(119)) * 10),
        (0, bytes(400) + bytes([1, 0, 2, 1]) + bytes(7)),
    )
    results = compare(label, table, cases)
    assert results[:5] == (1, 0, 1, 0, 0)
    assert compare(label, table, ((10, bytes([1, 0, 2, 0, 0])),)) == (118,)
    assert compare(label, table, cases[::-1]) == results[::-1]


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    previous = None
    saved = []
    for seed in (1, 2):
        data = workload.cases(seed)
        assert type(data) is dict and len(data) == 1
        (label, payload), = data.items()
        assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(table) is tuple and len(table) == 3
        assert all(type(r) is bytes and len(r) == 241 and max(r) < 241 for r in table)
        assert all(len(set(r)) > 1 for r in table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = 0
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            state, events = pair
            assert type(state) is int and 0 <= state <= 240
            assert type(events) is bytes and len(events) <= 65536 and max(events) < 3
            assert events.count(0) == 1200
            total += len(events)
        assert 32768 <= total <= 262144
        if previous is None:
            edges(label, table)
        else:
            assert (label, table) == previous[:2] and histories != previous[2]
        previous = label, table, histories
        saved.append((label, table, histories, compare(label, table, histories)))
        assert workload.cases(seed) == data
        print(seed, len(histories), "periods", total, "event bytes")
    for label, table, histories, answers in saved:
        assert answers == replay(table, histories) == workload.special(label, table, histories)
    print("All checks passed")


if __name__ == "__main__":
    main()
