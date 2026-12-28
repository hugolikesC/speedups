"""Differential checks for chronological printer histories."""

from itertools import product
from random import Random

from workload import cases, special


def replay(table, histories):
    result = []
    for initial, events in histories:
        current = initial
        for code in events:
            current = table[code][current]
        result.append(current)
    return tuple(result)


def verify(label, table, histories):
    expected = replay(table, histories)
    answers = special(label, table, histories)
    assert type(answers) is tuple and all(type(s) is int for s in answers)
    assert answers == expected
    return answers, expected


def transitions(label, table):
    assert type(table) is tuple and len(table) == 8
    singles = []
    for code, row in enumerate(table):
        assert type(row) is bytes and len(row) == 204
        assert max(row) < 204 and len(set(row)) > 1
        for initial, value in enumerate(row):
            route, slips = divmod(initial, 51)
            if code in (0, 1, 2, 3):
                route = code
            elif code == 4:
                slips = 50
            else:
                for _ in range((1, 2, 3)[code - 5]):
                    if slips:
                        slips -= 1
            assert divmod(value, 51) == (route, slips)
            singles.append((initial, bytes((code,))))
    verify(label, table, tuple(singles))


def boundaries(label, table):
    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(204)))
    assert verify(label, table, ((57, bytes((6, 3, 4, 7))),))[0] == (200,)
    for code in range(8):
        events = bytes((code,)) * 33
        verify(label, table, tuple((s, events) for s in range(204)))
    for length in (31, 32, 33, 60):
        batch = tuple((initial, bytes((first,)) * (length - 1) + bytes((last,)))
                      for first, last in product(range(8), repeat=2)
                      for initial in (0, 1, 50, 101, 203))
        verify(label, table, batch)
    verify(label, table, ((156, bytes((3, 0, 2, 1)) * 16384),
                          (203, bytes((5,)) * 65535 + bytes((4,))),
                          (151, bytes((0, 0, 4, 3, 6, 1, 7, 4)) * 64)))


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        label, payload = next(iter(jobs.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = 0
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            initial, events = pair
            assert type(initial) is int and 0 <= initial < 204
            assert type(events) is bytes and len(events) <= 65536
            assert all(e < 8 for e in events)
            total += len(events)
        assert 32768 <= total <= 262144
        if previous is None:
            transitions(label, table)
            boundaries(label, table)
        else:
            assert (label, table) == previous[:2] and histories != previous[2]
        previous = label, table, histories
        saved.append(verify(label, table, histories))
        saved.append(verify(label, table, histories[::-1]))
        draw = Random(seed).random
        mixed = tuple((s, bytes(int(draw() * 8) for _ in range(33 + s % 91)))
                      for s in range(204))
        saved.append(verify(label, table, mixed))
        print(seed, len(histories), total, sum(s % 51 == 50 for s, _ in histories))
    assert all(answers == expected for answers, expected in saved)
    print("checks passed")


if __name__ == "__main__":
    main()
