"""Check the ticket counter against chronological table evaluation."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def compare(label, table, histories):
    expected = reference(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(s) is int for s in result)
    assert result == expected
    return result, expected


def sample(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1
    label, = data
    assert type(label) is str and label == "Tram occupancy from ticket taps"
    job = data[label]
    assert type(job) is tuple and len(job) == 2
    table, histories = job
    assert type(table) is tuple and len(table) == 2
    assert type(histories) is tuple and len(histories) == 96
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 193 and len(set(row)) > 1
        for state, successor in enumerate(row):
            assert successor == max(0, min(192, state + 2 * event - 1))
    starts = set()
    total = 0
    for history in histories:
        assert type(history) is tuple and len(history) == 2
        initial, events = history
        assert type(initial) is int and 0 <= initial <= 192
        assert type(events) is bytes and 512 <= len(events) <= 1536
        assert set(events) <= {0, 1}
        starts.add(initial)
        total += len(events)
    assert len(starts) == len(histories)
    assert {0, 1, 2, 190, 191, 192} <= starts
    assert 32768 <= total <= 262144
    saved = compare(label, table, histories)
    compare(label, table, histories[::-1])
    assert cases(seed) == data
    print("seed", seed, "histories", len(histories), "events", total)
    return label, table, histories, saved


def main():
    a, table, first, saved = sample(1)
    b, other, second, later = sample(2)
    assert a == b and table == other and first != second
    compare(a, table, ())
    compare(a, table, tuple((s, b"") for s in range(193)))
    for event in (0, 1):
        tests = tuple((s, bytes((event,))) for s in range(193))
        assert compare(a, table, tests)[0] == tuple(table[event])

    # Equal totals can give distinct answers at a limit.
    ordered = ((0, b"\x00\x01"), (0, b"\x01\x00"),
               (192, b"\x00\x01"), (192, b"\x01\x00"))
    assert compare(a, table, ordered)[0] == (1, 0, 192, 191)
    states = (0, 1, 31, 32, 33, 96, 159, 160, 161, 191, 192)
    for n in range(2, 7):
        compare(a, table, tuple((s, bytes(taps)) for taps in product((0, 1), repeat=n)
                                for s in states))

    off, on = b"\x00", b"\x01"
    for n in (31, 32, 33, 63, 64, 65, 96, 192, 193, 257):
        bursts = (off * n, on * n, off * n + on * n, on * n + off * n,
                  (on + off) * n, on * n + off * (n + 1) + on * 5)
        compare(a, table, tuple((s, stream) for stream in bursts for s in states))
    compare(a, table, ((0, off * 65536), (192, on * 65536),
                       (96, (on + off) * 32768), (192, on * 65535 + off)))
    assert saved[0] == saved[1] and later[0] == later[1]
    print("All ticket counter checks passed")


if __name__ == "__main__":
    main()
