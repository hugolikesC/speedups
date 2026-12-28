"""Run with python3 -B check.py in this directory."""

from itertools import product

from workload import cases, special


def reference(table, histories):
    result = []
    for state, events in histories:
        for code in events:
            state = table[code][state]
        result.append(state)
    return tuple(result)


def verify(label, table, histories):
    expected = reference(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(s) is int for s in actual)
    assert actual == expected
    return actual


def batch(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    label, job = next(iter(jobs.items()))
    assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(job) is tuple and len(job) == 2
    table, histories = job
    assert type(table) is tuple and len(table) == 4
    for row in table:
        assert type(row) is bytes and len(row) == 25 and max(row) < 25
        assert len(set(row)) > 1
    assert type(histories) is tuple and len(histories) == 18
    total = 0
    for item in histories:
        assert type(item) is tuple and len(item) == 2
        start, events = item
        assert type(start) is int and 0 <= start <= 24
        assert type(events) is bytes and len(events) <= 65536
        assert all(event < 4 for event in events)
        total += len(events)
    assert 32768 <= total <= 262144
    answer = verify(label, table, histories)
    assert verify(label, table, histories[::-1]) == answer[::-1]
    print("Seed", seed, "histories", len(histories), "events", total)
    return label, table, histories, answer


def edges(label, table):
    assert verify(label, table, ()) == ()
    states = tuple(range(25))

    def every_start(events):
        return verify(label, table, tuple((s, events) for s in states))

    assert every_start(b"") == states
    for s in states:
        available, docks = s, 24 - s
        effects = (s - int(available > 0), s + int(docks > 0),
                   s + min(4, docks), s - min(4, available))
        assert tuple(row[s] for row in table) == effects

    # Exercise both the direct rule and the backward rule on small words.
    pairs = bytes((0, 1))
    for n in range(5):
        for sequence in product(range(4), repeat=n):
            events = bytes(sequence)
            every_start(events)
            every_start(pairs * 13 + events)

    # The last transfer encountered in reverse can pass an endpoint.
    assert every_start(pairs * 20 + b"\x02" * 6 + b"\x01" + b"\x00" * 7) == (17,) * 25
    assert every_start(pairs * 20 + b"\x03" * 6 + b"\x00" + b"\x01" * 7) == (7,) * 25
    assert every_start(b"\x00" * 24) == (0,) * 25
    assert every_start(b"\x01" * 25) == (24,) * 25
    assert every_start(pairs * 500) == tuple(max(1, s) for s in states)
    assert verify(label, table, ((13, pairs * 32768),)) == (13,)


if __name__ == "__main__":
    first, second = batch(1), batch(2)
    assert first[:2] == second[:2] and first[2] != second[2]
    edges(*first[:2])
    for _, table, histories, answer in (first, second):
        assert answer == reference(table, histories)
    print("Transitions, boundaries, ordering and saved answers passed")
