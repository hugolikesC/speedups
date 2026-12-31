"""Validate exact native Python types, JSON syntax and table constraints."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique(pairs):
    document = dict(pairs)
    assert len(document) == len(pairs)
    return document


def outside(document):
    assert type(document) is dict and document.keys() == {"red", "blue"}
    errors = []
    for name, rows in document.items():
        assert type(name) is str and type(rows) is list and len(rows) <= 16_384
        for i, row in enumerate(rows):
            assert type(row) is list and len(row) == 4
            for j, value in enumerate(row):
                assert type(value) is int
                if not -1_000_000 <= value <= 1_000_000:
                    errors.append((name, i, j, value))
    return errors


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    total = 0
    faults = {"below": ("blue", 0, 0, -1_000_001),
              "above": ("blue", 0, 3, 1_000_001)}
    for i, item in enumerate(examples):
        assert type(item) is tuple and len(item) == 3
        label, raw, expected = item
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) <= 8 << 20
        total += len(raw)
        if i < 4:
            decoded = json.loads(raw, object_pairs_hook=unique)
            assert not outside(decoded) and not outside(expected)
            assert decoded == expected
            if label == "capacity":
                assert len(decoded["red"]) == len(decoded["blue"]) == 16_384
                for red, blue in zip(decoded["red"], decoded["blue"]):
                    assert all(a == -b for a, b in zip(red, blue))
                assert all(sum(row) == 0 for row in decoded["red"])
            continue
        assert expected is None
        if label in faults:
            decoded = json.loads(raw, object_pairs_hook=unique)
            assert outside(decoded) == [faults[label]]
            continue
        try:
            json.loads(raw, object_pairs_hook=unique)
        except json.JSONDecodeError:
            if label == "padded":
                assert b"-" + b"0" * 8192 + b"7" in raw
                repaired = raw.replace(b"0" * 8192, b"", 1)
            else:
                assert label == "unclosed" and raw.endswith(b"]}")
                repaired = raw[:-1] + b"]}"
            assert not outside(json.loads(repaired, object_pairs_hook=unique))
        else:
            raise AssertionError(label)

    assert labels == {"compact", "spaced", "digits", "capacity",
                      "below", "above", "padded", "unclosed"}
    assert total < 3 << 20
    print("Verified eight documents containing", total, "bytes")


if __name__ == "__main__":
    main()
