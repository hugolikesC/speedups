"""Run python3 -B check.py path/to/trial.py with the BC trial."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
from sys import argv

from workloads import cases, label, special


def oracle(payload):
    kind, rows, requests = payload
    assert kind == "sensor"
    current = list(rows)
    reports = []
    for patch, k in requests:
        assert 0 <= k <= len(rows)
        for i, row in patch:
            assert 0 <= i < len(rows)
            current[i] = row
        end = 0
        report = []
        for row in current[:k]:
            if row[0] is not None:
                end = row[0]
            points = tuple(accumulate(row[1:], initial=end))[1:]
            report.append(points)
            end = points[-1]
        reports.append(tuple(report))
    return tuple(reports)


def immutable(value):
    if type(value) is tuple:
        return all(immutable(x) for x in value)
    return value is None or type(value) in (int, str)


def verify(trial, payload):
    assert immutable(payload) and len(repr(payload)) < 2**20
    expected = oracle(payload)
    saved = []
    for method in (trial.direct, trial.strong, trial.optimized, special):
        answer = method(payload)
        assert type(answer) is tuple and answer == expected, method.__name__
        for report in answer:
            assert type(report) is tuple
            for row in report:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int for x in row)
        saved.append(answer)
    return saved, expected


def edges():
    a = (540, 5, 2, 15, 5)
    b = (None, 5, 1, 18, 3)
    c = (555, 5, 1, 20, 6)
    d = (None, 5, 2, 14, 6)
    yield "sensor", (a,), (((), 0), (((0, b),), 0), ((), 1), (((0, a),), 1))
    # Remove a boundary outside a short report, then add it back elsewhere.
    yield "sensor", (a, b, b, c, b, b), (
        ((), 2), (((3, b), (0, c)), 1), ((), 5), (((2, a),), 2), ((), 6),
        (((4, c), (4, b), (1, d)), 0), ((), 3), ((), 6), ((), 6))
    # Changes with the same final time must still replace earlier milestones.
    yield "sensor", (a, b, c), (((), 3), (((0, (540, 5, 2, 14, 6)),), 3),
                               (((1, b), (2, c)), 1), ((), 3))
    # The underlying packet contract also permits signed changes and zero anchors.
    change = (None, -3, 0, 2, 1)
    reset = (0, 1, 2, 3, 4)
    yield "sensor", (change,) * 70, (
        ((), 70), (((63, reset), (1, b), (65, a)), 2), ((), 64),
        (((63, change), (69, c)), 32), ((), 69), ((), 70))


def main(path):
    spec = spec_from_file_location("prefix_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    generated, saved = [], []
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        for job in samples.values():
            saved.append(verify(trial, job))
        assert samples == cases(seed)
        generated.append(samples)
    assert all(generated[0][name] != generated[1][name] for name in generated[0])
    for job in edges():
        saved.append(verify(trial, job))
    assert all(answer == expected for results, expected in saved for answer in results)
    print("Two seeds and four edge jobs passed for all four methods.")


if __name__ == "__main__":
    main(argv[1])
