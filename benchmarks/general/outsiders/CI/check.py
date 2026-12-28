"""Run with the path of the trial module as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from workloads import cases, label, special


def load(path):
    spec = spec_from_file_location("comparison_trial", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    _, initial, frames = payload
    rows = list(initial)
    counts = []
    decisions = []
    for changes, limit in frames:
        for i, row in changes:
            rows[i] = row
        busy = 0
        for row in rows:
            delta = sum(abs(row[j] - row[j - 1]) for j in range(1, len(row)))
            busy += delta >= 80 * (len(row) - 1)
        counts.append(busy)
        decisions.append(busy >= limit)
    return tuple(decisions), counts


def compare(trial, payload):
    expected, counts = reference(payload)
    for method in (special, trial.direct, trial.strong, trial.optimized):
        result = method(payload)
        assert type(result) is tuple and all(type(v) is bool for v in result)
        assert result == expected, (method.__name__, payload, expected, result)
    return counts


def validate(payload):
    assert type(payload) is tuple and len(repr(payload)) < 2**20
    tag, initial, frames = payload
    assert type(tag) is str and tag == "sensor"
    assert type(initial) is tuple and len(initial) == 32
    assert type(frames) is tuple and len(frames) == 16

    def line(row):
        assert type(row) is bytes and len(row) == 48 and set(row) <= {0, 255}

    for row in initial:
        line(row)
    for frame in frames:
        assert type(frame) is tuple
        edits, threshold = frame
        assert type(edits) is tuple and type(threshold) is int
        for edit in edits:
            assert type(edit) is tuple
            i, row = edit
            assert type(i) is int and 0 <= i < len(initial)
            line(row)


def extra(trial):
    flat, striped = bytes(8), bytes([0, 255]) * 4
    compare(trial, ("sensor", (flat,), ()))
    # Exactly 16 changes in 51 gaps gives a mean difference of 80.
    edge = striped * 2 + bytes(36)
    below = striped * 2 + bytes([255]) * 36
    assert compare(trial, ("sensor", (edge, below), (((), 1), ((), 2)))) == [1, 1]
    gray = bytes((0, 80, 160, 80))
    initial = flat, striped, gray, below, edge
    frames = (((), 0), ((), 6), (((2, flat), (2, gray)), 3),
              (((1, flat),) * 5, 3), (((3, striped), (3, flat), (3, gray)), 3),
              (tuple(enumerate(initial[::-1])), 3), ((), 4))
    compare(trial, ("sensor", initial, frames))
    for width in range(2, 9):
        for pixels in product((0, 255), repeat=width):
            compare(trial, ("sensor", (bytes(pixels),), (((), 1),)))


def main(trial):
    descriptions = label()
    assert type(descriptions) is tuple and len(descriptions) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in descriptions)
    saved = []
    earlier = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            validate(job)
            if earlier is not None:
                assert job != earlier[name]
            saved.append((special(job), reference(job)[0]))
            counts = compare(trial, job)
            print(seed, name, "edits", sum(len(e) for e, _ in job[2]),
                  "busy rows", min(counts), max(counts), "warnings", sum(special(job)))
        earlier = jobs
    extra(trial)
    assert all(reply == expected for reply, expected in saved)
    print("checks passed")


if __name__ == "__main__":
    main(load(argv[1]))
