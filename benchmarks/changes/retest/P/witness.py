"""Reproduce stale answers in the original adaptive evaluator."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from controls import direct, validate
from E import candidate

run = candidate.run
METHODS = {"direct": direct, "validate": validate, "E": run}


def source_digest():
    return sha256(Path(candidate.__file__).read_bytes()).hexdigest()


def value(request, read):
    return read(request)


def dashboard():
    """A full panel, an edit, a drill-down, and a bulk refresh of other tiles."""
    panel = [f"tile/{i}" for i in range(24)]
    frames = [
        ({}, panel.copy()),
        ({panel[0]: 5}, []),
        ({}, [panel[0]]),
        (dict.fromkeys(panel[3:], 1), panel.copy()),
    ]
    return value, {}, frames


def counters():
    """Two counters displayed in five places. No split trial or clock calls."""
    return value, {}, [
        ({}, list("abbbb")),
        ({"a": 1}, list("abbbb")),
        ({"a": 2}, list("abbbb")),
        ({"a": 3}, []),
        ({}, ["a"]),
        ({"b": 4}, list("abbbb")),
    ]


def replay(method, case):
    evaluate, initial, frames = case
    return list(method(evaluate, initial, iter(frames)))


def verify(actual, expected):
    if len(actual) != len(expected) or len({id(row) for row in actual}) != len(actual):
        raise AssertionError("missing or reused output lists")
    if any(type(a) is not list or len(a) != len(b) for a, b in zip(actual, expected)):
        raise AssertionError("wrong output shape")
    return [(i, j, x, y) for i, (xs, ys) in enumerate(zip(expected, actual), 1)
            for j, (x, y) in enumerate(zip(xs, ys), 1)
            if type(x) is not type(y) or x != y]


def differences(case, method=run):
    expected = replay(direct, case)
    if verify(replay(validate, case), expected):
        raise AssertionError("the two controls disagree")
    return verify(replay(method, case), expected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-correct", action="store_true", help="exit 1 on mismatch")
    args = parser.parse_args()
    failed = False
    for make in dashboard, counters:
        defects = differences(make())
        if not defects:
            print(f"{make.__name__} matches the controls.")
        for i, j, want, got in defects:
            print(f"{make.__name__} frame {i}, item {j}. Expected {want!r}, got {got!r}.")
            failed = True
    if failed and args.require_correct:
        raise SystemExit(1)
