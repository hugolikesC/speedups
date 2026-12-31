"""Validate table shapes and confirm each bad ending has one local repair."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def _unique(pairs):
    document = dict(pairs)
    assert len(pairs) == len(document)
    return document


def _decode(raw):
    return json.loads(raw.decode("ascii"), object_pairs_hook=_unique)


def _violation(document):
    if type(document) is not dict or set(document) != {"red", "blue"}:
        return "names"
    for table in document.values():
        if type(table) is not list or len(table) > 16384:
            return "height"
        for row in table:
            if type(row) is not list or len(row) != 4:
                return "width"
            if any(type(v) is not int or abs(v) > 1_000_000 for v in row):
                return "integer"
    return None


def _check_invalid(label, raw, full, reference):
    # All errors must follow the last row's first three fields.
    assert raw.startswith(full[:-len(b'-1000000]]}')])
    if label in {"digits", "extra"}:
        document = _decode(raw)
        rows = document["red"]
        if label == "digits":
            assert _violation(document) == "integer"
            assert len(rows) == 16384 and rows[-1][3] == -(10**256)
            rows[-1][3] = -1_000_000
        else:
            assert _violation(document) == "height"
            assert len(rows) == 16385 and rows[-1] == [0, 0, 0, 0]
            rows.pop()
        assert _violation(document) is None and document == reference
        return
    try:
        _decode(raw)
    except json.JSONDecodeError as error:
        assert error.pos >= len(raw) - 12
    else:
        raise AssertionError(label)
    if label == "leading":
        zero = raw.rindex(b"-0") + 1
        repaired = raw[:zero] + raw[zero + 1:]
    else:
        assert label == "bracket"
        repaired = raw[:-1] + b"]" + raw[-1:]
    assert repaired == full and _decode(repaired) == reference


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    assert all(type(item) is tuple and len(item) == 3 for item in records)
    labels = [item[0] for item in records]
    assert all(type(s) is str and s.isascii() and s.isalpha() and s.islower() for s in labels)
    assert len(set(labels)) == 8
    assert set(labels[:4]) == {"empty", "spaced", "split", "full"}
    assert set(labels[4:]) == {"digits", "extra", "leading", "bracket"}
    assert all(type(raw) is bytes and 0 < len(raw) <= 8 * 1024**2 for _, raw, _ in records)
    assert sum(len(raw) for _, raw, _ in records) < 3 * 1024**2
    for label, raw, expected in records[:4]:
        actual = _decode(raw)
        assert _violation(actual) is None and _violation(expected) is None
        assert actual == expected, label
        if label == "split":
            assert raw[4095:4103] == b"-1000000"
        if label == "full":
            assert len(actual["red"]) == 16384
            full, reference = raw, actual
    for label, raw, expected in records[4:]:
        assert expected is None
        _check_invalid(label, raw, full, reference)
    print("OK")


if __name__ == "__main__":
    main()
