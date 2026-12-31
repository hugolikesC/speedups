"""Validate documents independently, including the location of late mutations."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def signed(value):
    return type(value) is int and -1_000_000 <= value <= 1_000_000


def violation(doc):
    if type(doc) is not list or len(doc) != 3:
        return "document"
    state, schedule, ticks = doc
    if type(state) is not list or not 1 <= len(state) <= 16 or not all(map(signed, state)):
        return "state"
    d = len(state)
    if type(schedule) is not list or not 1 <= len(schedule) <= 16:
        return "schedule"
    for matrix in schedule:
        if type(matrix) is not list or len(matrix) != d:
            return "height"
        for row in matrix:
            if type(row) is not list or len(row) != d + 1:
                return "width"
            if not all(map(signed, row)):
                return "coefficient"
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        return "ticks"
    return None


def main():
    suite = cases()
    assert len(suite) == 8 and suite == cases()
    assert sum(len(raw) for _, raw, _ in suite) < 3 * 1024**2
    documents = {}
    reasons = (None,) * 4 + ("syntax", "syntax", "ticks", "width")
    for case, reason in zip(suite, reasons):
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and re.fullmatch("[a-z]+", label)
        assert label not in documents
        assert type(raw) is bytes and 0 < len(raw) <= 128 * 1024
        documents[label] = raw
        assert (expected is None) == (reason is not None)
        try:
            parsed = json.loads(raw.decode("ascii"))
        except json.JSONDecodeError:
            assert reason == "syntax"
            continue
        assert violation(parsed) == reason
        if reason is None:
            assert violation(expected) is None and parsed == expected
        elif reason == "ticks":
            assert parsed[2] == 10**255
            parsed[2] = 10**15
            assert parsed == suite[2][2]
        elif reason == "width":
            assert len(parsed[1][-1][-1]) == 16
            parsed[1][-1][-1].append(999995)
            assert parsed == suite[2][2]

    assert len(documents["padded"]) == 131072
    assert documents["truncated"] + b"]" == documents["padded"]
    assert documents["leading"].replace(b"-01", b"-1") == documents["echoes"]
    assert len(documents["tiny"]) == 17
    assert documents["overflow"].startswith(documents["columns"][:-1])
    assert len(set(documents.values())) == 8
    print("All eight cases passed.")


if __name__ == "__main__":
    main()
