"""Small differential checks for the inventory histories."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    answers = []
    for initial, events in histories:
        state = initial
        for code in events:
            state = table[code][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == reference(table, histories)
    return result


def validate(label, table, histories):
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 80 and set(label) <= set(" -abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    assert type(table) is tuple and len(table) == 10
    for event, units in enumerate((-1, -2, -3, -4, -6, -12, 1, 12, 24, 36)):
        row = table[event]
        assert type(row) is bytes and len(row) == 121 and len(set(row)) > 1
        for i, successor in enumerate(row):
            balance = i - 24 + units
            assert successor == 24 + max(-24, min(96, balance))
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, events = pair
        assert type(initial) is int and 0 <= initial < 121
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < len(table) for event in events)
    lengths = [len(events) for _, events in histories]
    assert 32768 <= sum(lengths) <= 262144
    assert min(lengths) <= 12 and max(lengths) >= 3240
    return sum(lengths)


def edges(label, table):
    verify(label, table, ())
    for code in range(len(table)):
        one = tuple((x, bytes([code])) for x in range(121))
        assert verify(label, table, one) == tuple(table[code])
    empty = tuple((x, b"") for x in range(121))
    saved = verify(label, table, empty)
    example = ((26, bytes([3, 7])), (0, bytes([0, 6])), (120, bytes([9, 5])))
    assert verify(label, table, example) == (34, 1, 108)
    # Both directions of saturation, exact hits, overshoots and no saturation.
    for n in (119, 120, 121, 122):
        verify(label, table, tuple((x, bytes([event]) * n)
                                  for event in (0, 6) for x in (0, 24, 77, 120)))
    for seq in product((0, 5, 6, 9), repeat=4):
        events = bytes([0, 6]) * 60 + bytes(seq)
        verify(label, table, tuple((x, events) for x in (0, 1, 24, 119, 120)))
    verify(label, table, ((42, bytes([5, 7]) * 32768), (2, bytes([9]) * 200),
                          (98, bytes([5]) * 200), (74, b""), (74, b"")))
    assert saved == tuple(range(121))


def main():
    prior = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        label, payload = next(iter(jobs.items()))
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        count = validate(label, table, histories)
        saved = verify(label, table, histories)
        assert verify(label, table, histories[::-1]) == saved[::-1]
        if prior is not None:
            assert (label, table) == prior[:2] and histories != prior[2]
        prior = label, table, histories
        print("seed", seed, len(histories), "histories", count, "event bytes")
    edges(label, table)
    print("checks passed")


if __name__ == "__main__":
    main()
