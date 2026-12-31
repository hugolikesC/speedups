"""Check decoded values and isolate the defect in each rejected document."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_object(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def out_of_range(document):
    assert type(document) is dict and set(document) == {"red", "blue"}
    errors = []
    for key, rows in document.items():
        assert type(key) is str
        assert type(rows) is list and len(rows) <= 16384
        for i, row in enumerate(rows):
            assert type(row) is list and len(row) == 4
            for j, value in enumerate(row):
                assert type(value) is int
                if not -1000000 <= value <= 1000000:
                    errors.append((key, i, j, value))
    return errors


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    labels = set()
    repairs = {"doubled": (b"00", b"0"), "padded": (b"-01", b"-1"), "late": (b"-00", b"-0")}
    size = 0
    for index, case in enumerate(suite):
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) <= 8 * 1024**2
        size += len(raw)
        assert (expected is None) == (index >= 4)
        try:
            decoded = json.loads(raw, object_pairs_hook=unique_object)
        except json.JSONDecodeError:
            assert label in repairs and expected is None
            bad, good = repairs[label]
            assert raw.count(bad) == 1
            fixed = raw.replace(bad, good, 1)
            assert not out_of_range(json.loads(fixed, object_pairs_hook=unique_object))
            if label == "late":
                assert fixed == suite[3][1]
            continue

        errors = out_of_range(decoded)
        if expected is None:
            assert label == "huge" and errors == [("red", 0, 2, -(10**512))]
        else:
            assert not errors and not out_of_range(expected)
            assert decoded == expected
            size += len(json.dumps(expected, separators=(",", ":")))
            if label == "full":
                assert all(len(rows) == 16384 for rows in decoded.values())
    assert labels == {"empty", "paired", "spaced", "full", "doubled", "padded", "late", "huge"}
    assert size < 3 * 1024**2


if __name__ == "__main__":
    main()
