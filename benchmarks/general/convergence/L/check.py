"""Compare the manual solver with chronological table replay and the queue rule."""

from random import Random

from workload import cases, special


def forward(table, histories):
    result = []
    for state, events in histories:
        for code in events:
            state = table[code][state]
        result.append(state)
    return tuple(result)


def verify(label, table, histories):
    answer = special(label, table, histories)
    assert type(answer) is tuple and all(type(state) is int for state in answer)
    expected = forward(table, histories)
    assert answer == expected
    return answer, expected


def generated(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1
    assert batch == cases(seed)
    label, = batch
    assert type(label) is str and label.isascii() and 0 < len(label) <= 80
    assert all(c.isalpha() or c in " -" for c in label)
    job = batch[label]
    assert type(job) is tuple and len(job) == 2
    table, histories = job
    assert type(table) is tuple and len(table) == 256
    assert all(type(row) is bytes and len(row) == 25 and max(row) < 25
               and len(set(row)) > 1 for row in table)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for history in histories:
        assert type(history) is tuple and len(history) == 2
        initial, events = history
        assert type(initial) is int and 0 <= initial <= 24
        assert type(events) is bytes and len(events) <= 65536
        assert len(events) % 32 == 0 and all(code < len(table) for code in events)
    total = sum(len(events) for _, events in histories)
    assert 32768 <= total <= 262144
    print("Seed", seed, "histories", len(histories), "event bytes", total)
    return label, table, histories


def check_transitions(label, table):
    for code, row in enumerate(table):
        incoming, available = divmod(code, 16)
        for pending, result in enumerate(row):
            waiting = pending + incoming
            served = min(available, waiting)
            overflow = max(0, waiting - served - 24)
            assert result == waiting - served - overflow
        singles = tuple((i, bytes((code,))) for i in range(25))
        verify(label, table, singles)

    # All ordered pairs of the 31 distinct net movements at every start.
    movements = tuple(range(16)) + tuple(range(16, 256, 16))
    for left in movements:
        pairs = tuple((i, bytes((left, right))) for i in range(25) for right in movements)
        verify(label, table, pairs)


def suffix_ranges(label, table):
    # Reading backward, first drop by d and then rise by w. The final
    # run visits any possible total between those extremes. This covers
    # every (minimum, maximum, total) with spread below the carry limit.
    for w in range(24):
        for d in range(w + 1):
            tail = bytes((16,)) * w + bytes((1,)) * d
            paths = tuple((i, bytes((1,)) * fall + tail)
                          for fall in range(w + 1) for i in range(25))
            verify(label, table, paths)


def boundaries(label, table):
    verify(label, table, ())
    empty = tuple((i, b"") for i in range(24, -1, -1))
    assert verify(label, table, empty)[0] == tuple(range(24, -1, -1))
    drained = bytes((8, 8, 8, 0x93))
    filled = bytes((0xC4, 0xC4, 0xC4, 0x25))
    for codes, value in ((drained, 6), (filled, 21)):
        answers, _ = verify(label, table, tuple((i, codes) for i in range(25)))
        assert answers == (value,) * 25

    # Net zero alone cannot predict whether a boundary was crossed.
    paths = ((0, bytes((15, 240))), (24, bytes((240, 15))),
             (5, bytes((33, 18)) * 32768), (5, bytes(65536)))
    assert verify(label, table, paths)[0] == (15, 9, 5, 5)


def main():
    saved = []
    first = None
    for seed in (1, 2):
        label, table, histories = generated(seed)
        if first is None:
            first = label, table, histories
        else:
            assert (label, table) == first[:2] and histories != first[2]
        saved.append(verify(label, table, histories))
        assert verify(label, table, histories[::-1])[0] == saved[-1][0][::-1]

        rng = Random(seed)
        mixed = tuple((i, bytes(rng.getrandbits(8) for _ in range(size)))
                      for size in (3, 9, 23, 87) for i in range(25))
        verify(label, table, mixed)
    check_transitions(label, table)
    boundaries(label, table)
    suffix_ranges(label, table)
    assert all(got == expected for got, expected in saved)
    print("All transition, history, boundary, order and retention checks passed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
