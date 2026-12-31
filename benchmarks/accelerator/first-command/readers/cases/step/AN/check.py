"""Use standard JSON decoding followed by independent shape checks."""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


LIMIT = 128 * 1024


def signed(x):
    return type(x) is int and -1000000 <= x <= 1000000


def violation(value):
    if type(value) is not list or len(value) != 3:
        return "document length"
    state, schedule, ticks = value
    if type(state) is not list or not 1 <= len(state) <= 16:
        return "state width"
    if not all(map(signed, state)):
        return "state entry"
    if type(schedule) is not list or not 1 <= len(schedule) <= 16:
        return "schedule length"
    for matrix in schedule:
        if type(matrix) is not list or len(matrix) != len(state):
            return "matrix height"
        for row in matrix:
            if type(row) is not list or len(row) != len(state) + 1:
                return "row width"
            if not all(map(signed, row)):
                return "matrix entry"
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        return "tick count"
    return None


def main():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8
    assert fixtures == cases()
    failures = {
        "empty": "schedule length",
        "missing": "JSON syntax",
        "pair": "document length",
        "hollow": "row width",
    }
    documents = {}
    parsed = {}
    for i, item in enumerate(fixtures):
        assert type(item) is tuple and len(item) == 3
        label, raw, expected = item
        assert type(label) is str and re.fullmatch("[a-z]+", label)
        assert label not in documents
        assert type(raw) is bytes and 0 < len(raw) <= LIMIT and raw.isascii()
        documents[label] = raw
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            error = "JSON syntax"
        else:
            parsed[label] = value
            error = violation(value)
        if i < 4:
            assert label not in failures and error is None
            assert violation(expected) is None and parsed[label] == expected
        else:
            assert expected is None and error == failures[label]

    assert sum(map(len, documents.values())) < 3 * 1024**2
    assert documents["signed"].count(b"-0") == 3
    assert parsed["empty"][1] == [] and len(parsed["pair"]) == 2
    assert len(documents["full"]) == len(documents["hollow"]) == LIMIT
    full, hollow = parsed["full"], parsed["hollow"]
    assert len(full[0]) == len(full[1]) == 16
    assert full[1][-1][-1] == [0] * 17 and hollow[1][-1][-1] == []
    hollow[1][-1][-1] = [0] * 17
    assert hollow == full
    print("Verified four exact results, one syntax error and three schema errors")


if __name__ == "__main__":
    main()
