"""Independent state checks for the parcel sorting application."""

from itertools import product
from random import Random

from workload import cases, special


def expected_transition(event, state):
    # Model the route and the two indicators separately.
    package = ("empty", "waiting", "A", "B", "unreadable")[state // 4]
    a, b = state % 2, (state // 2) % 2
    if event == 0:
        package = "waiting"
    elif event in (1, 2, 3) and package in ("waiting", "unreadable"):
        package = ("A", "B", "unreadable")[event - 1]
    elif event == 4:
        if (package == "A" and a == 0) or (package == "B" and b == 0):
            package = "empty"
    elif event == 5:
        package = "empty"
    elif event in (6, 7):
        a = 7 - event
    elif event in (8, 9):
        b = 9 - event
    return {"empty": 0, "waiting": 4, "A": 8, "B": 12, "unreadable": 16}[package] + a + 2 * b


def replay(table, initial, events):
    state = initial
    for event in events:
        state = table[event][state]
    return state


def verify(label, table, histories):
    expected = tuple(replay(table, state, events) for state, events in histories)
    got = special(label, table, histories)
    assert type(got) is tuple and all(type(s) is int for s in got)
    assert got == expected
    return got, expected


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    label, = jobs
    assert type(label) is str and label.isascii() and label.isprintable() and 1 <= len(label) <= 80
    assert type(jobs[label]) is tuple and len(jobs[label]) == 2
    table, histories = jobs[label]
    assert type(table) is tuple and len(table) == 10
    for e, successors in enumerate(table):
        assert type(successors) is bytes and len(successors) == 20
        assert len(set(successors)) > 1
        assert successors == bytes(expected_transition(e, s) for s in range(20))
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, events = pair
        assert type(initial) is int and 0 <= initial < 20
        assert type(events) is bytes and len(events) <= 65536
        assert all(e < 10 for e in events)
    sizes = tuple(len(events) for _, events in histories)
    assert 32768 <= sum(sizes) <= 262144
    assert min(sizes) <= 16 and max(sizes) >= 5000
    print("seed, lanes, bytes, shortest, longest", seed, len(sizes), sum(sizes), min(sizes), max(sizes))
    return label, table, histories, verify(label, table, histories)


def edges(label, table):
    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(20)))
    verify(label, table, tuple((s, bytes([e])) for s in range(20) for e in range(10)))
    verify(label, table, tuple((s, bytes([a, b]))
                               for s, a, b in product(range(20), range(10), range(10))))

    # Omitted, repeated and reversed flag changes before a new package.
    choices_a = (b"", bytes([6]), bytes([7]), bytes([6, 7]), bytes([7, 6]))
    choices_b = (b"", bytes([8]), bytes([9]), bytes([8, 9]), bytes([9, 8]))
    for tail in ((0, 1, 4), (0, 3, 2, 4), (0, 1, 2, 7, 4), (5,), (0,)):
        verify(label, table, tuple((s, bytes([3]) * 70 + a + b + bytes(tail))
                                   for s, a, b in product(range(20), choices_a, choices_b)))
    verify(label, table, ((9, bytes([4]) * 70), (9, bytes([0]) + bytes([3]) * 80),
                          (19, bytes([7, 9]) * 200), (1, bytes([0, 1, 4, 7, 4]))))
    assert special(label, table, ((1, bytes([0, 1, 4, 7, 4])),)) == (0,)


def arbitrary(label, table, seed):
    draw = Random(seed).random
    for n in (63, 64, 65, 256, 1024):
        histories = tuple((s, bytes(int(draw() * 10) for _ in range(n))) for s in range(20))
        verify(label, table, histories)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks.")
    a, b = generated(1), generated(2)
    assert a[:2] == b[:2] and a[2] != b[2]
    edges(*a[:2])
    for seed in (1, 2):
        arbitrary(*a[:2], seed)
    for label, table, histories, (got, expected) in (b, a):
        verify(label, table, histories[::-1])
        assert got == expected
    print("All checks passed.")
