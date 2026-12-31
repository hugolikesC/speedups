"""Validate fixture bytes and decoded values independently of any reader."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def issues(document):
    assert type(document) is list and len(document) == 3
    state, schedule, ticks = document
    assert type(state) is list and 1 <= len(state) <= 16
    assert type(schedule) is list and 1 <= len(schedule) <= 16
    d = len(state)
    faults = []
    for item in state:
        assert type(item) is int and abs(item) <= 10**6
    for m, matrix in enumerate(schedule):
        assert type(matrix) is list and len(matrix) == d
        for r, row in enumerate(matrix):
            assert type(row) is list
            if len(row) != d + 1:
                faults.append(("width", m, r))
            for item in row:
                assert type(item) is int and abs(item) <= 10**6
    assert type(ticks) is int
    if not 0 <= ticks <= 10**15:
        faults.append(("ticks",))
    return faults


def check():
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    assert sum(len(raw) for _, raw, _ in records) < 3 * 1024**2
    inputs = {}
    for i, record in enumerate(records):
        assert type(record) is tuple and len(record) == 3
        label, raw, expected = record
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in inputs
        assert type(raw) is bytes and raw.isascii() and len(raw) <= 128 * 1024
        inputs[label] = raw
        assert (expected is None) == (i >= 4)
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            assert expected is None
            if label == "clipped":
                assert exc.pos == len(raw) and raw + b"]" == inputs["dense"]
            else:
                assert label == "leading" and raw[exc.pos - 1:exc.pos] == b"0"
                assert raw[:exc.pos - 1] + raw[exc.pos:] == inputs["dense"]
            continue
        errors = issues(parsed)
        if i < 4:
            assert not errors and not issues(expected)
            assert parsed == expected
            if label in ("dense", "signed"):
                state, schedule, ticks = parsed
                assert len(state) == len(schedule) == 16
                assert not any(byte in raw for byte in (b" ", b"\n", b"\r", b"\t"))
                if label == "signed":
                    assert min(state) == -10**6 and max(state) == 10**6 and ticks == 10**15
            continue
        if label == "wide":
            assert errors == [("width", 15, 15)]
            assert parsed[1][-1][-1].pop(-2) == 8
            assert parsed == json.loads(inputs["dense"])
        else:
            assert label == "overflow" and errors == [("ticks",)]
            assert parsed[2] == 10**501 + 1
            assert parsed[:2] == json.loads(inputs["tiny"])[:2]

    assert len(inputs["tiny"]) == 17
    assert len(inputs["dense"]) == 9287
    assert len(inputs["padded"]) == 128 * 1024 and inputs["padded"].count(b"-0") == 3


if __name__ == "__main__":
    check()
    print("Checks passed.")
