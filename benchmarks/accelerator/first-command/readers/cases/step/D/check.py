"""Independently decode the input bytes and verify every expected value."""

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


LIMIT = 131072


def signed(value):
    return type(value) is int and -1000000 <= value <= 1000000


def violation(doc):
    if type(doc) is not list or len(doc) != 3:
        return "document"
    state, schedule, ticks = doc
    if type(state) is not list or not 1 <= len(state) <= 16 or not all(map(signed, state)):
        return "state"
    if type(schedule) is not list or not 1 <= len(schedule) <= 16:
        return "schedule"
    for m, matrix in enumerate(schedule):
        if type(matrix) is not list or len(matrix) != len(state):
            return "matrix"
        for i, row in enumerate(matrix):
            if type(row) is not list or len(row) != len(state) + 1:
                return "width", m, i
            if not all(map(signed, row)):
                return "entry"
    if type(ticks) is not int or not 0 <= ticks <= 1000000000000000:
        return "ticks"
    return None


def main():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8 and fixtures == cases()
    assert all(type(case) is tuple and len(case) == 3 for case in fixtures)
    assert sum(len(raw) for _, raw, _ in fixtures) < 3 * 1024**2
    good = {}
    labels = set()
    for i, (label, raw, expected) in enumerate(fixtures):
        assert type(label) is str and re.fullmatch("[a-z]+", label) and label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) <= LIMIT
        assert (expected is None) == (i >= 4)
        if expected is not None:
            parsed = json.loads(raw.decode("ascii"))
            assert violation(parsed) is None and violation(expected) is None
            assert parsed == expected
            good[label] = raw, parsed
            continue

        # Every defect preserves the valid twin up to its final few tokens.
        reference, answer = good["limit" if label == "truncated" else "packed"]
        assert raw.startswith(reference[:-24])
        try:
            parsed = json.loads(raw.decode("ascii"))
        except json.JSONDecodeError as error:
            assert error.pos >= len(raw) - 24
            if label == "truncated":
                assert raw + b"]" == reference
            else:
                assert label == "leading"
                assert raw.replace(b"-01]]]", b"-1]]]") == reference
            continue

        if label == "short":
            assert violation(parsed) == ("width", 15, 15)
            assert len(parsed[1][15][15]) == 16
            parsed[1][15][15].append(-1)
        else:
            assert label == "overflow" and violation(parsed) == "ticks"
            assert parsed[2] == 10**511
            parsed[2] = 10**15
        assert violation(parsed) is None and parsed == answer

    assert labels == {"tiny", "signed", "packed", "limit", "truncated",
                      "leading", "short", "overflow"}
    assert len(good["limit"][0]) == LIMIT
    assert good["packed"][1][2] == 10**15
    for label in ("limit", "packed"):
        state, schedule, _ = good[label][1]
        assert len(state) == len(schedule) == 16
    print("All eight input fixtures checked")


if __name__ == "__main__":
    main()
