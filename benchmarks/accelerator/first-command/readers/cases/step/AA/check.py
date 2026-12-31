"""Independent JSON and shape checks for all eight documents."""

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def vector(items, size):
    return (type(items) is list and len(items) == size and
            all(type(x) is int and -1000000 <= x <= 1000000 for x in items))


def schema(obj):
    if type(obj) is not list or len(obj) != 3:
        return "envelope"
    state, schedule, ticks = obj
    if type(state) is not list or not 1 <= len(state) <= 16:
        return "dimension"
    d = len(state)
    if not vector(state, d):
        return "state"
    if type(schedule) is not list or not 1 <= len(schedule) <= 16:
        return "schedule"
    for matrix in schedule:
        if type(matrix) is not list or len(matrix) != d:
            return "rows"
        if not all(vector(row, d + 1) for row in matrix):
            return "entries"
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        return "ticks"
    return None


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8 and suite == cases()
    errors = {"vertical": "syntax", "split": "syntax",
              "overshoot": "ticks", "excess": "size"}
    documents = {}
    for i, record in enumerate(suite):
        assert type(record) is tuple and len(record) == 3
        label, raw, expected = record
        assert type(label) is str and re.fullmatch("[a-z]+", label)
        assert label not in documents
        assert type(raw) is bytes and raw.isascii()
        documents[label] = raw
        assert (expected is None) == (i >= 4)
        try:
            obj = json.loads(raw.decode("ascii"))
        except json.JSONDecodeError:
            problem = "syntax"
        else:
            problem = schema(obj)
            if len(raw) > 128 * 1024:
                assert problem is None
                problem = "size"
        if i < 4:
            assert problem is None and schema(expected) is None, label
            assert obj == expected, label
        else:
            assert problem == errors[label], label

    assert sum(map(len, documents.values())) < 3 * 1024**2
    assert documents["vertical"].replace(b"\v", b"") == documents["tiny"]
    assert documents["split"].replace(b"-\r\n\t", b"-") == documents["mixed"]
    assert all(ch in documents["mixed"] for ch in b"\r\n\t ")
    assert documents["mixed"].count(b"-0") == 3
    state, schedule, ticks = json.loads(documents["overshoot"])
    assert len(state) == len(schedule) == 16 and ticks == 2**256
    assert [state, schedule, 31] == json.loads(documents["indented"])
    boundary = documents["boundary"]
    assert len(boundary) == 128 * 1024 and boundary[65535:65537] == b"-1"
    assert documents["excess"] == boundary + b" "
    print("OK  4 exact JSON answers, 2 syntax errors, 1 tick overflow, 1 size error")


if __name__ == "__main__":
    main()
