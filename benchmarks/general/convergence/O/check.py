"""Differential checks for the fare card inventory histories."""

from itertools import product
from string import ascii_letters

import workload


def reference(table, histories):
    answers = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    expected = reference(table, histories)
    result = workload.special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    assert workload.special(label, table, histories[::-1]) == expected[::-1]
    assert result == expected
    return result


def properties(seed):
    jobs = workload.cases(seed)
    assert type(jobs) is dict and len(jobs) == 1
    assert jobs == workload.cases(seed)
    label, = jobs
    assert type(label) is str and 1 <= len(label) <= 80
    assert all(c in ascii_letters + " -" for c in label)
    payload = jobs[label]
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    assert type(table) is tuple and len(table) == 2
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 161 and len(set(row)) > 1
        for state, successor in enumerate(row):
            expected = max(0, state - 1) if code == 0 else min(160, state + 40)
            assert successor == expected and successor < len(row)
    assert type(histories) is tuple and len(histories) == 48
    size = 0
    for entry in histories:
        assert type(entry) is tuple and len(entry) == 2
        initial, events = entry
        assert type(initial) is int and 0 <= initial <= 160
        assert type(events) is bytes and len(events) <= 65_536
        assert all(code in (0, 1) for code in events)
        size += len(events)
    assert 32_768 <= size <= 262_144
    result = verify(label, table, histories)
    print("seed", seed, "histories", len(histories), "events", size)
    return label, table, histories, result


def edges(label, table):
    assert verify(label, table, ()) == ()
    states = range(161)
    assert verify(label, table, tuple((x, b"") for x in states)) == tuple(states)
    singles = tuple((x, bytes([code])) for code in range(2) for x in states)
    assert verify(label, table, singles) == tuple(table[0] + table[1])

    # Opposite order matters even for a net change of zero.
    fill = b"\x01"
    take = bytes(40)
    examples = ((0, fill + take), (0, take + fill), (160, fill + take),
                (160, take + fill), (3, fill * 4 + bytes(35)),
                (140, bytes(160) + fill + bytes(7)))
    assert verify(label, table, examples) == (0, 40, 120, 160, 125, 33)
    for n in range(9):
        histories = tuple((x, bytes(seq)) for seq in product((0, 1), repeat=n)
                          for x in (0, 1, 39, 40, 41, 119, 120, 121, 159, 160))
        verify(label, table, histories)
    for run in (1, 39, 40, 41, 159, 160, 161, 320):
        events = bytes(run) + fill * 2 + bytes(run // 2)
        verify(label, table, tuple((x, events) for x in states))
    verify(label, table, ((160, bytes(65_536)), (0, fill * 65_536)))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for these checks")
    label, table, histories, saved = properties(1)
    label2, table2, histories2, other = properties(2)
    assert (label, table) == (label2, table2)
    assert histories != histories2 and saved != other
    edges(label, table)
    assert saved == reference(table, histories)
    assert other == reference(table2, histories2)
    print("All ordered answers, transitions and boundary cases passed.")


if __name__ == "__main__":
    main()
