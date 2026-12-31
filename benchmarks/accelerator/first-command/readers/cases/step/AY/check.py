"""Decode and validate the test inputs without executing a schedule."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def read_integer(token):
    # Short conversions also work with Python's decimal digit limit enabled.
    if len(token) <= 17:
        return int(token)
    negative = token.startswith("-")
    digits = token[1:] if negative else token
    value = 0
    for i in range(0, len(digits), 12):
        part = digits[i:i + 12]
        value = value * 10**len(part) + int(part)
    return -value if negative else value


def problems(doc):
    if type(doc) is not list or len(doc) != 3:
        return ["document"]
    state, schedule, ticks = doc
    if type(state) is not list or not 1 <= len(state) <= 16:
        return ["dimension"]
    if type(schedule) is not list or not 1 <= len(schedule) <= 16:
        return ["schedule"]
    d = len(state)
    errors = []

    def check_entry(x, field):
        if type(x) is not int or not -1000000 <= x <= 1000000:
            errors.append(field)

    for x in state:
        check_entry(x, "state")
    for matrix in schedule:
        if type(matrix) is not list or len(matrix) != d:
            return ["matrix"]
        for row in matrix:
            if type(row) is not list or len(row) != d + 1:
                return ["row"]
            for x in row:
                check_entry(x, "entry")
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        errors.append("ticks")
    return errors


def check():
    rows = cases()
    assert type(rows) is tuple and len(rows) == 8 and rows == cases()
    seen = set()
    total = 0
    for i, row in enumerate(rows):
        assert type(row) is tuple and len(row) == 3
        name, raw, expected = row
        assert type(name) is str and name.isascii() and name.isalpha()
        assert name.islower() and name not in seen
        seen.add(name)
        assert type(raw) is bytes and 0 < len(raw) <= 128 * 1024
        total += len(raw)
        assert (expected is None) == (i >= 4)
        try:
            doc = json.loads(raw.decode("ascii"), parse_int=read_integer)
        except json.JSONDecodeError:
            assert name == "leading" and expected is None
            assert json.loads(raw.replace(b"-01", b"-1")) == [[1], [[[-1, 2]]], 3]
            continue
        if i < 4:
            assert not problems(doc) and not problems(expected)
            assert doc == expected == json.loads(raw)
            if name == "padded":
                assert len(raw) == 128 * 1024
            if name == "grid":
                assert len(doc[0]) == len(doc[1]) == 16 and doc[2] == 10**15
        else:
            reason = {"below": "state", "above": "entry", "negative": "ticks"}
            assert problems(doc) == [reason[name]]
            if name == "negative":
                assert doc[2] == -(10**5000)
            elif name == "above":
                assert doc[1][-1][-1][-1] == 1000001
            else:
                assert doc[0] == [-1000001]
    assert total < 3 * 1024 * 1024


if __name__ == "__main__":
    check()
