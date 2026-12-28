"""Check the supplied trusted trial module and the camera track specialist."""

import importlib.util
from random import Random
import sys

from workloads import cases, label, special


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert expected is None or type(expected) is int
        assert actual == expected


def reference(payload):
    # Work in absolute coordinates. A changed relative motion translates
    # all subsequent positions, including the edited sample.
    _, initial, events = payload
    coordinates = []
    x = 0
    for _, right, left in initial:
        x += right - left
        coordinates.append(x)
    rows = list(initial)
    expected = []
    for event in events:
        if type(event) is tuple:
            i, replacement = event
            _, old_right, old_left = rows[i]
            rows[i] = replacement
            offset = replacement[1] + old_left - replacement[2] - old_right
            for j in range(i, len(rows)):
                coordinates[j] += offset
        else:
            for j, pos in enumerate(coordinates):
                if pos >= event:
                    expected.append((j, rows[j][0], pos))
                    break
            else:
                expected.append(None)
    return tuple(expected)


def compare(trial, payload):
    expected = reference(payload)
    assert len(repr(payload)) < 2**20 and len(repr(expected)) < 2**20
    held = special(payload)
    for evaluate in (trial.direct, trial.strong, trial.optimized, special):
        exact(evaluate(payload), expected)
    # Ending mid-gesture or immediately after a replacement leaves all
    # earlier answers unchanged.
    for count in (1, 2, len(payload[2]) // 2):
        shorter = payload[:2] + (payload[2][:count],)
        exact(special(shorter), reference(shorter))
    exact(held, expected)
    return expected


def track_checks(payload, grouped):
    assert type(payload) is tuple and len(payload) == 3
    kind, initial, events = payload
    assert kind == "stock" and type(kind) is str
    assert type(initial) is type(events) is tuple
    assert len(events) == 80
    rows = list(initial)
    positions = []
    current = 0
    for i, row in enumerate(rows):
        assert type(row) is tuple and len(row) == 3 and all(type(v) is int for v in row)
        time, right, left = row
        assert time == 100 * i and min(right, left) == 0
        current += right - left
        positions.append(current)
    assert any(r == l == 0 for _, r, l in initial)
    assert any(l > 0 for _, _, l in initial) and any(r > 0 for _, r, _ in initial)

    for j in range(0, len(events), 4):
        guide, opening, closing, after = events[j:j + 4]
        assert type(guide) is type(after) is int and guide == after and guide % 16 == 0
        deltas = []
        for edit in (opening, closing):
            assert type(edit) is tuple and len(edit) == 2
            i, row = edit
            assert type(i) is int and 0 < i < len(rows)
            assert type(row) is tuple and len(row) == 3 and all(type(v) is int for v in row)
            assert row[0] == 100 * i and min(row[1], row[2]) == 0
            deltas.append(row[1] - row[2] - rows[i][1] + rows[i][2])
            rows[i] = row
        assert deltas[0] > 0 and deltas[0] == -deltas[1]
        lo, hi = sorted((opening[0], closing[0]))
        assert hi > lo and (hi - lo > 1) == grouped
        shift = deltas[0] if lo == opening[0] else deltas[1]
        for i in range(lo, hi):
            positions[i] += shift
        assert min(positions) >= 0 and guide in positions[lo:hi]


def edges():
    yield "stock", (), (1, 0)
    yield "stock", ((1, 3, 1),), ((0, (1, 7, 3)),)
    # A flat prefix, equal movements with changed timestamps and a miss.
    yield "stock", ((5, 3, 0), (8, 0, 0), (10, 4, 2)), (
        3, 5, 6, (0, (4, 4, 1)), 3, (2, (10, 5, 0)), 2, 8)
    # The coordinate returns to its old value before the maximum does.
    yield "stock", ((0, 0, 0), (100, 5, 0), (200, 0, 3), (300, 1, 0),
                    (400, 1, 0), (500, 3, 0)), (
        5, (1, (100, 3, 0)), (2, (200, 0, 1)), 5, 4, 0, 8,
        (1, (100, 8, 0)), (2, (200, 0, 6)), 6, 8)
    # The maximum stays fixed while a change in position reaches the end.
    yield "stock", ((0, 7, 0), (100, 0, 5), (200, 2, 0), (300, 5, 0)), (
        10, (1, (100, 0, 4)), 7, 10, (3, (300, 4, 0)), 2,
        (0, (0, 2, 0)), (0, (0, 8, 0)), 10)
    # A hit stops repair at sample 1. The next edit preserves the newly
    # cached pair there, but sample 2 still depends on the original pair.
    yield "stock", ((0, 0, 0), (1, 1, 0), (2, 1, 0), (3, 1, 0), (4, 1, 0)), (
        (1, (1, 3, 0)), 3, (0, (0, 1, 0)), (1, (1, 2, 0)), 6)
    # Independent, nonconserving edits with multiple pending replacements.
    for seed in (1, 2):
        rng = Random(seed)
        for n in (1, 9, 31, 32, 33, 75):
            def sample(i):
                return 10 * i, rng.randrange(9), rng.randrange(9)
            rows = tuple(sample(i) for i in range(n))
            events = []
            for _ in range(24):
                for _ in range(rng.randrange(5)):
                    i = rng.randrange(n)
                    events.append((i, sample(i)))
                events.append(rng.randrange(50))
            yield "stock", rows, tuple(events)


def main(trial):
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert data == cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data["ordinary"][1] == data["adverse"][1]
        for name, payload in data.items():
            if previous is not None:
                assert payload != previous[name]
            track_checks(payload, name == "adverse")
            answers = compare(trial, payload)
            assert len(answers) == 40
            print(seed, name, len(payload[1]), "samples", len(answers), "answers")
        previous = data
    extra = 0
    for job in edges():
        compare(trial, job)
        extra += 1
    print("Ordered outputs and exact types match. Additional checks", extra)


if __name__ == "__main__":
    if len(sys.argv) != 2 or not __debug__:
        raise SystemExit("Run python3 -B -bb check.py path/to/trial.py")
    spec = importlib.util.spec_from_file_location("crossing_trial", sys.argv[1])
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    main(trial)
