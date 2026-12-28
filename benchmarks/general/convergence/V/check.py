"""Check the queue rule, generator contract and final answers independently."""

from workload import cases, special


def _forward(table, initial, events):
    state = initial
    for event in events:
        state = table[event][state]
    return state


def _check(label, table, histories):
    expected = tuple(_forward(table, start, stream) for start, stream in histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(v) is int for v in result)
    assert result == expected
    return result, expected


def _validate(label, table, histories):
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    assert type(table) is tuple and len(table) == 25
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 33
        assert max(row) < 33 and len(set(row)) > 1
        slots, incoming = divmod(code, 5)
        for state, after in enumerate(row):
            retained = state - min(state, slots)
            admitted = min(incoming, 32 - retained)
            assert after == retained + admitted
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for item in histories:
        assert type(item) is tuple and len(item) == 2
        start, events = item
        assert type(start) is int and 0 <= start < 33
        assert type(events) is bytes and len(events) <= 65536
        assert all(e < 25 for e in events)
    assert 32768 <= sum(len(e) for _, e in histories) <= 262144


def main():
    saved = []
    earlier = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        label, payload = next(iter(jobs.items()))
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        _validate(label, table, histories)
        if earlier is not None:
            assert (label, table) == earlier[:2] and histories != earlier[2]
        earlier = label, table, histories
        saved.append(_check(label, table, histories))

    _check(label, table, ())
    _check(label, table, tuple((i, b"") for i in reversed(range(33))))
    _check(label, table, tuple((i, bytes((e,))) for i in range(33) for e in range(25)))

    # Exercise each transition inside the reverse pass after a neutral prefix.
    _check(label, table, tuple((i, bytes(7) + bytes((e,)))
                               for e in range(25) for i in reversed(range(33))))
    streams = (bytes(101), bytes(range(25)) * 5, bytes((24,)) * 97,
               bytes((4, 20)) * 65, bytes((20, 4)) * 65,
               bytes(63) + bytes((4,)) * 8, bytes(66) + bytes((20,)) * 8,
               bytes((2, 15, 3, 10, 17, 9)) * 25)
    extra = tuple((i, s) for s in streams for i in (0, 32, 1, 31, 16, 9, 16))
    _check(label, table, extra + extra[::-1])
    assert all(reply == expected for reply, expected in saved)
    print("Generator, transitions, complete histories and saved answers passed.")


if __name__ == "__main__":
    main()
