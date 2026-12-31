"""Validate the documents with the standard JSON reader and a separate schema pass."""

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_names(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs)
    return obj


def decode(raw):
    return json.loads(raw.decode("ascii"), object_pairs_hook=unique_names)


def bounds_errors(obj):
    assert type(obj) is dict and set(obj) == {"red", "blue"}
    errors = []
    for name, rows in obj.items():
        assert type(name) is str and type(rows) is list and len(rows) <= 16384
        for i, row in enumerate(rows):
            assert type(row) is list and len(row) == 4
            for j, value in enumerate(row):
                assert type(value) is int
                if not -1000000 <= value <= 1000000:
                    errors.append((name, i, j, value))
    return errors


def verify_full(obj):
    red, blue = obj["red"], obj["blue"]
    assert len(red) == len(blue) == 16384
    for i, row in enumerate(red):
        assert blue[-1 - i] == row[::-1]
        assert sum(row) == 0
        assert min(map(abs, row)) == 1000000 - i
    for rows in (red, blue):
        for col in zip(*rows):
            assert min(col) == -1000000 and max(col) == 1000000


def verify_syntax_fault(label, raw):
    try:
        decode(raw)
    except json.JSONDecodeError:
        pass
    else:
        raise AssertionError(label)
    if label == "padded":
        pad = b"0" * 256
        assert raw.count(pad) == 1
        repaired = decode(raw.replace(pad, b"", 1))
        assert repaired == {"red": [[0, -1000000, 1, 2]], "blue": []}
    else:
        assert label == "cutoff" and raw.endswith(b"]}")
        repaired = decode(raw[:-1] + b"]}")
        assert repaired == {"red": [], "blue": [[-1000000, 1000000, 0, 999999]]}
    assert not bounds_errors(repaired)


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    faults = {"above": ("blue", 16383, 3, 1000001), "below": ("blue", 0, 0, -1000001)}
    labels = set()
    size = 0
    for i, record in enumerate(records):
        assert type(record) is tuple and len(record) == 3
        label, raw, expected = record
        assert type(label) is str and re.fullmatch("[a-z]+", label) and label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) <= 8 * 1024**2
        size += len(raw)
        if i < 4:
            actual = decode(raw)
            assert not bounds_errors(actual) and not bounds_errors(expected)
            assert actual == expected
            size += len(json.dumps(expected, separators=(",", ":")).encode("ascii"))
            if label == "packed":
                verify_full(actual)
        else:
            assert expected is None
            if label in faults:
                actual = decode(raw)
                assert bounds_errors(actual) == [faults[label]]
            else:
                verify_syntax_fault(label, raw)
    assert labels == {"empty", "limits", "spaced", "packed", "above", "below", "padded", "cutoff"}
    assert size < 3 * 1024**2


if __name__ == "__main__":
    main()
