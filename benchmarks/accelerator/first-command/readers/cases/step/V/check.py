"""Check the reader fixtures without applying any of the matrices."""

from decimal import Decimal
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def _integer(token):
    # Decimal reads an integer token exactly even above the host digit limit.
    return int(Decimal(token))


def _errors(document):
    assert type(document) is list and len(document) == 3
    state, schedule, ticks = document
    assert type(state) is list and 1 <= len(state) <= 16
    assert type(schedule) is list and 1 <= len(schedule) <= 16
    assert type(ticks) is int
    errors = []
    for i, value in enumerate(state):
        assert type(value) is int
        if not -10**6 <= value <= 10**6:
            errors.append(("state", i, value))
    for k, matrix in enumerate(schedule):
        assert type(matrix) is list and len(matrix) == len(state)
        for i, row in enumerate(matrix):
            assert type(row) is list and len(row) == len(state) + 1
            for j, value in enumerate(row):
                assert type(value) is int
                if not -10**6 <= value <= 10**6:
                    errors.append(("schedule", k, i, j, value))
    if not 0 <= ticks <= 10**15:
        errors.append(("ticks", ticks))
    return errors


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8 and suite == cases()
    faults = {
        "below": ("state", 0, -1000001),
        "above": ("schedule", 15, 15, 16, 1000001),
        "late": ("ticks", 10**15 + 1),
        "wide": ("ticks", -(10**8192)),
    }
    inputs = {}
    total = 0
    for index, case in enumerate(suite):
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and re.fullmatch("[a-z]+", label)
        assert label not in inputs and type(raw) is bytes and raw.isascii()
        assert 0 < len(raw) <= 128 * 1024
        inputs[label] = raw
        total += len(raw)
        decoded = json.loads(raw, parse_int=_integer)
        if index < 4:
            assert label not in faults and _errors(decoded) == []
            assert _errors(expected) == [] and expected == decoded == json.loads(raw)
        else:
            assert expected is None and _errors(decoded) == [faults[label]]

    assert total < 3 * 1024 * 1024
    assert len(inputs["full"]) == len(inputs["above"]) == 128 * 1024
    assert inputs["signed"].count(b"-0") == 3
    assert len(set(inputs.values())) == 8
    # Each one-unit change must leave every other input byte intact.
    for valid, invalid in (("limits", "below"), ("full", "above"), ("limits", "late")):
        a, b = inputs[valid], inputs[invalid]
        assert len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1


if __name__ == "__main__":
    check()
