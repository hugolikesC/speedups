"""Verify fixture shape, exact values, and the reason for each rejection."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def distinct(pairs):
    mapping = dict(pairs)
    assert len(mapping) == len(pairs)
    return mapping


def violations(tables):
    assert type(tables) is dict and set(tables) == {"red", "blue"}
    reasons = []
    for name, rows in tables.items():
        assert type(name) is str and type(rows) is list
        if len(rows) > 16384:
            reasons.append(("rows", name, len(rows)))
        for i, row in enumerate(rows):
            assert type(row) is list and len(row) == 4
            for j, value in enumerate(row):
                assert type(value) is int
                if abs(value) > 1000000:
                    reasons.append(("value", name, i, j, value))
    return reasons


def check_valid(label, decoded):
    if label == "empty":
        assert decoded == {"blue": [], "red": []}
    elif label == "spaced":
        assert decoded["blue"] == [[0] * 4]
        assert decoded["red"] == [[-10**6, 10**6, 0, -7]]
    elif label == "dense":
        assert len(decoded["red"]) == 16384 and len(decoded["blue"]) == 4097
        for name, rows in decoded.items():
            for i, row in enumerate(rows):
                code = 0
                for digit in reversed(row):
                    assert -2 <= digit <= 9
                    code = code * 12 + digit + 2
                assert code == (i if name == "red" else 12**4 - 1 - i)
    else:
        assert label == "wide"
        assert len(decoded["blue"]) == 1025 and len(decoded["red"]) == 33
        units = (1, 10, 100, 1000, 10000, 100000, 1000000)
        for name, rows in decoded.items():
            for i, (a, b, c, d) in enumerate(rows):
                index = i if name == "blue" else 32 - i
                assert a == -units[index % 7] and a + b == -1
                assert c + index == 1000000 and c + d == 0


def check_invalid(label, raw):
    if label in ("unfinished", "padded"):
        try:
            json.loads(raw, object_pairs_hook=distinct)
        except json.JSONDecodeError as error:
            if label == "unfinished":
                assert error.pos == len(raw)
                corrected = raw + b"}"
            else:
                assert raw.count(b"-01") == 1 and raw[error.pos - 2:error.pos + 1] == b"-01"
                corrected = raw.replace(b"-01", b"-1")
        else:
            raise AssertionError(label)
        assert not violations(json.loads(corrected, object_pairs_hook=distinct))
        return
    decoded = json.loads(raw, object_pairs_hook=distinct)
    if label == "oversize":
        assert violations(decoded) == [("rows", "red", 16385)]
    else:
        assert label == "overflow"
        assert violations(decoded) == [("value", "red", 0, 3, -(10**256 + 1))]


def check():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    total = 0
    for i, example in enumerate(examples):
        assert type(example) is tuple and len(example) == 3
        label, raw, expected = example
        assert type(label) is str and re.fullmatch("[a-z]+", label) and label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) <= 8 * 1024**2
        total += len(raw)
        if i < 4:
            decoded = json.loads(raw, object_pairs_hook=distinct)
            assert not violations(decoded) and not violations(expected)
            assert decoded == expected
            check_valid(label, decoded)
        else:
            assert expected is None
            check_invalid(label, raw)
    assert total < 3 * 1024**2
    print("Verified eight fixtures using", total, "input bytes")


if __name__ == "__main__":
    check()
