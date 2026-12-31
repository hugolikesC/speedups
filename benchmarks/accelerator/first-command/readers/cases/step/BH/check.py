"""Use standard JSON decoding and independent schedule validation."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reject_noninteger(token):
    raise AssertionError(token)


def issues(raw, value):
    problems = []
    if len(raw) > 131072:
        problems.append("size")
    assert type(value) is list and len(value) == 3
    state, schedule, ticks = value
    assert type(state) is list and 1 <= len(state) <= 16
    assert type(schedule) is list and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 1000000000000000
    assert all(type(v) is int and -1000000 <= v <= 1000000 for v in state)
    for i, matrix in enumerate(schedule):
        assert type(matrix) is list and len(matrix) == len(state)
        for j, row in enumerate(matrix):
            assert type(row) is list and len(row) == len(state) + 1
            for k, x in enumerate(row):
                assert type(x) is int
                if not -1000000 <= x <= 1000000:
                    problems.append((i, j, k, x))
    return problems


def check():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8 and fixtures == cases()
    assert sum(len(row[1]) for row in fixtures) < 3 * 1024 * 1024
    errors = {"oversize": ["size"], "overweight": [(3, 3, 4, -1000001)]}
    syntax = {"padded", "truncated"}
    inputs, decoded = {}, {}
    for i, fixture in enumerate(fixtures):
        assert type(fixture) is tuple and len(fixture) == 3
        label, raw, expected = fixture
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in inputs and type(raw) is bytes and raw.isascii()
        assert (expected is None) == (i >= 4)
        inputs[label] = raw
        try:
            actual = json.loads(raw, parse_float=reject_noninteger, parse_constant=reject_noninteger)
        except json.JSONDecodeError:
            assert label in syntax and expected is None
            continue
        decoded[label] = actual
        if expected is None:
            assert label in errors and issues(raw, actual) == errors[label]
        else:
            assert not issues(raw, expected) and not issues(raw, actual)
            assert expected == actual

    assert inputs.keys() - decoded.keys() == syntax
    assert len(inputs["pallet"]) < 24
    assert inputs["crossdock"].count(b"-0") == 3 and decoded["crossdock"][2] == 0
    assert decoded["depots"][2] == 10**15
    assert len(inputs["sorter"]) == 131072
    assert len(decoded["sorter"][0]) == len(decoded["sorter"][1]) == 16
    assert inputs["oversize"] == inputs["sorter"] + b"\n"
    assert decoded["oversize"] == decoded["sorter"]
    assert inputs["padded"].replace(b",04]", b",4]") == inputs["pallet"]
    assert inputs["truncated"] + b"]" == inputs["sorter"].rstrip()
    assert inputs["overweight"].replace(b"-1000001", b"-1000000") == inputs["depots"]


if __name__ == "__main__":
    check()
