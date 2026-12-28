"""Validate the generator, every transition, and complete ordered replies."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


def reference(table, histories):
    replies = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        replies.append(state)
    return tuple(replies)


def compare(module, label, table, histories):
    expected = reference(table, histories)
    actual = module.special(label, table, histories)
    assert type(actual) is tuple and all(type(s) is int for s in actual)
    assert actual == expected
    return actual


def validate_table(table):
    assert type(table) is tuple and len(table) == 4
    for row in table:
        assert type(row) is bytes and len(row) == 24 and max(row) < 24
    assert [i for i, row in enumerate(table) if len(set(row)) == 1] == [3]
    for state in range(24):
        advanced = (state + 4) % 24
        live = advanced if state % 4 == 3 else advanced + 1
        callback = advanced - advanced % 4
        assert tuple(t[state] for t in table) == (live, callback, advanced, 0)


def validate_histories(histories):
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = resets = 0
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        state, events = pair
        assert type(state) is int and 0 <= state < 24
        assert type(events) is bytes and 280 <= len(events) <= 400
        assert max(events) < 4
        total += len(events)
        resets += events.count(3)
    assert 32768 <= total <= 262144
    return total, resets


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    spec = spec_from_file_location("dispatch", Path(__file__).with_name("workload.py"))
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    saved = []
    for seed in (1, 2):
        cases = app.cases(seed)
        assert type(cases) is dict and len(cases) == 1 and cases == app.cases(seed)
        label, job = next(iter(cases.items()))
        assert type(label) is str and 1 <= len(label) <= 80
        assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
        assert type(job) is tuple and len(job) == 2
        table, histories = job
        validate_table(table)
        total, resets = validate_histories(histories)
        if saved:
            assert label == saved[0][0] and table == saved[0][1] and histories != saved[0][2]
        answers = compare(app, label, table, histories)
        saved.append((label, table, histories, answers))
        assert compare(app, label, table, histories[::-1]) == answers[::-1]
        print("seed", seed, len(histories), "histories", total, "events", resets, "handovers")

    assert compare(app, label, table, ()) == ()
    short = tuple(bytes(path) for n in range(6) for path in product(range(4), repeat=n))
    for state in range(24):
        replies = compare(app, label, table, tuple((state, path) for path in short))
        assert replies[0] == state
    edges = ((22, bytes((0, 2, 1))), (22, bytes((0, 3, 0, 2, 0))),
             (23, b""), (0, bytes((3, 3))), (22, bytes((0, 2, 1))))
    assert compare(app, label, table, edges) == (8, 14, 23, 0, 8)
    long = ((7, bytes(65536)), (3, bytes([2])*65536), (22, bytes([3])*65536),
            (15, bytes((0, 1, 0, 2))*16384))
    compare(app, label, table, long)
    for old_label, old_table, old_histories, old_replies in saved:
        assert old_replies == reference(old_table, old_histories)
        assert compare(app, old_label, old_table, old_histories) == old_replies
    print("OK 96 transitions, 32760 short histories, long logs and saved replies")


if __name__ == "__main__":
    main()
