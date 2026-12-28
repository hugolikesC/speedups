"""Check all chart frames against a trial loaded from the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def place(columns, row):
    left, right, height, width = row
    for x in range(left, right - width + 1):
        if min(columns[x:x + width]) >= height:
            return x
    return None


def oracle(payload):
    _, initial, rows, edits = payload
    columns = list(initial)
    frames = [tuple(place(columns, row) for row in rows)]
    for i, value in edits:
        columns[i] = value
        frames.append(tuple(place(columns, row) for row in rows))
    return tuple(frames), tuple(columns)


def exact(a, b):
    assert type(a) is type(b), (a, b)
    if type(b) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            exact(x, y)
    else:
        assert a == b, (a, b)


def verify(trial, payload):
    expected = oracle(payload)
    for method in (trial.direct, trial.strong, trial.optimized, special):
        actual = method(payload)
        exact(actual, expected)
    return actual, expected


def edge_cases(trial):
    verify(trial, ("booking", (), (), ()))
    verify(trial, ("booking", (4,), (), ((0, 4), (0, 3))))
    # Fluctuating clearance moves the first fit across both window edges.
    verify(trial, ("booking", (4, 4, 1, 4, 4),
                   ((0, 5, 4, 2), (0, 5, 4, 2), (1, 4, 4, 3), (4, 5, 4, 1)),
                   ((0, 3), (0, 3), (2, 4), (4, 0), (2, 0), (0, 4))))
    # Runs and positions crossing several integer digits.
    verify(trial, ("booking", (5,) * 130,
                   ((0, 130, 5, 65), (62, 130, 5, 67), (79, 129, 6, 1)),
                   ((63, 0), (64, 0), (65, 0), (90, 6), (65, 5), (64, 5))))
    rows = tuple((a, b, h, w) for a in range(3) for b in range(a + 1, 4)
                 for h in (1, 2) for w in range(1, b - a + 1))
    for initial in product(range(3), repeat=3):
        edits = tuple((i, v) for i in range(3) for v in (0, 2, 1, initial[i]))
        verify(trial, ("booking", initial, rows, edits))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    labels = label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, payload in jobs.items():
            assert len(repr(payload)) < 1 << 20
            tag, cells, rows, edits = payload
            assert tag == "booking" and len(rows) == 56 and len(edits) == 48
            assert all(0 <= a < b <= len(cells) and h > 0 and 0 < w <= b - a
                       for a, b, h, w in rows)
            assert all(0 <= i < len(cells) and 0 <= v <= 24 for i, v in edits)
            assert all(0 <= x <= 24 for x in cells)
            result, expected = verify(trial, payload)
            saved.append((result, expected))
            frames = result[0]
            print(seed, name, len(frames), "frames,", len(frames) * len(rows), "answers")
        assert jobs == cases(seed)
        if seed == 1:
            first = jobs
        else:
            assert all(jobs[k] != first[k] for k in jobs)
    edge_cases(trial)
    for result, expected in saved:
        exact(result, expected)
    print("All checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
