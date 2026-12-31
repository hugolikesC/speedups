"""Check the input corpus independently of any candidate reader."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

CAP = 131072


def vector(row, width):
    return (type(row) is list and len(row) == width
            and all(type(x) is int and abs(x) <= 1000000 for x in row))


def schema(value):
    if type(value) is not list or len(value) != 3:
        return "document"
    state, matrices, ticks = value
    if type(state) is not list or not 1 <= len(state) <= 16:
        return "dimension"
    d = len(state)
    if not vector(state, d):
        return "state"
    if type(matrices) is not list or not 1 <= len(matrices) <= 16:
        return "schedule"
    for matrix in matrices:
        if type(matrix) is not list or len(matrix) != d:
            return "matrix"
        if not all(vector(row, d + 1) for row in matrix):
            return "row"
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        return "ticks"
    return None


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8 and suite == cases()
    faults = (None, None, None, None, "size", "syntax", "syntax", "ticks")
    labels = set()
    total = 0
    for case, fault in zip(suite, faults):
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii()
        total += len(raw)
        assert (len(raw) > CAP) == (fault == "size")
        assert (expected is None) == (fault is not None)
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            assert fault == "syntax", label
            continue
        assert fault != "syntax", label
        assert schema(value) == ("ticks" if fault == "ticks" else None), label
        if fault is None:
            assert schema(expected) is None and expected == value, label
        elif fault == "size":
            assert value == suite[3][2]
        else:
            assert value == [[0], [[[1, 0]]], 10**512]
    assert total < 3 * 1024 * 1024
    tiny, signed, near, full, over, cut, leading, huge = [c[1] for c in suite]
    assert len(tiny) < 20 and signed.count(b"-0") == 3
    assert len(near) == CAP - 1 and near.rstrip().endswith(b"]")
    assert len(full) == len(cut) == len(huge) == CAP
    assert full[65535:65543] == b"-1000000" and full.endswith(b"]")
    state, matrices, ticks = suite[3][2]
    assert len(state) == len(matrices) == 16 and ticks == 10**15
    assert over == full + b" " and cut == full[:-1] + b" "
    assert json.loads(leading.replace(b"-00", b"-0")) == [[0], [[[1, 0]]], 0]


if __name__ == "__main__":
    check()
