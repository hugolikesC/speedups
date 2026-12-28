"""Independent chronological replay and boundary checks."""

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
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual


def edges(label, table):
    starts = range(65)
    assert compare(label, table, ()) == ()
    assert compare(label, table, tuple((x, b'') for x in starts)) == tuple(starts)
    changes = (-1, -2, -3, -4, -6, 1, 2, 6, 12, 24)
    for event in range(75):
        batch = tuple((x, bytes((event,))) for x in starts)
        result = compare(label, table, batch)
        if event < 10:
            assert result == tuple(max(0, min(64, x + changes[event])) for x in starts)
        else:
            assert result == (event - 10,) * 65

    # A run can reach or overshoot either capacity before changing direction.
    paths = (
        (9, 9, 8, 6, 6, 2),
        (9, 9, 9, 4, 4),
        (4,) * 10 + (3, 6),
        (4,) * 11 + (8,),
        (9, 10, 74, 26, 0),
        (0, 9, 0, 9, 0, 9, 0),
    )
    for path in paths:
        compare(label, table, tuple((x, bytes(path)) for x in starts))
    for x in (0, 1, 16, 33, 63, 64):
        for first in (0, 4, 5, 9, 10, 26, 74):
            batch = tuple((x, bytes((first,) + rest))
                          for rest in product((0, 4, 5, 9, 10, 26, 74), repeat=3))
            compare(label, table, batch)
    assert compare(label, table, ((19, bytes((4, 8, 1))),)) == (23,)
    assert compare(label, table, ((64, bytes((9, 4))), (64, bytes((4, 9))))) == (58, 64)


def main():
    saved = []
    for seed in (1, 2):
        job = cases(seed)
        assert type(job) is dict and len(job) == 1 and job == cases(seed)
        label, = job
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in ' -' for c in label)
        assert type(job[label]) is tuple
        table, histories = job[label]
        assert type(table) is tuple and len(table) == 75
        assert all(type(row) is bytes and len(row) == 65 and max(row) < 65
                   for row in table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        total = resets = 0
        for pair in histories:
            assert type(pair) is tuple
            start, events = pair
            assert type(start) is int and 0 <= start < 65
            assert type(events) is bytes and len(events) <= 65536 and max(events) < 75
            marks = [i for i, event in enumerate(events) if event >= 10]
            assert len(marks) in (2, 3)
            assert all(b - a - 1 >= 232 for a, b in zip(marks, marks[1:] + [len(events)]))
            resets += len(marks)
            total += len(events)
        assert 32768 <= total <= 262144
        saved.append((label, table, histories, compare(label, table, histories)))
        print('seed', seed, 'histories', len(histories), 'events', total, 'counts', resets)

    assert saved[0][:2] == saved[1][:2] and saved[0][2] != saved[1][2]
    edges(label, table)
    for name, transitions, batch, answers in reversed(saved):
        assert special(name, transitions, batch[::-1]) == answers[::-1]
        assert answers == reference(transitions, batch)
    print('All checks passed.')


if __name__ == '__main__':
    main()
