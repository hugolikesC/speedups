"""Use the JSON decoder and a separate table validator on each pair."""

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_names(pairs):
    result = {}
    for name, table in pairs:
        assert name not in result
        result[name] = table
    return result


def defects(document):
    assert type(document) is dict and set(document) == {"red", "blue"}
    problems = []
    for name, table in document.items():
        assert type(name) is str and type(table) is list
        if len(table) > 16384:
            problems.append((name, "rows", len(table)))
        for row in table:
            assert type(row) is list and len(row) == 4
            for field in row:
                assert type(field) is int
                if not -1000000 <= field <= 1000000:
                    problems.append((name, "value", field))
    return problems


def check():
    samples = cases()
    assert type(samples) is tuple and len(samples) == 8
    seen = set()
    size = 0
    for i, record in enumerate(samples):
        assert type(record) is tuple and len(record) == 3
        label, raw, expected = record
        assert type(label) is str and re.fullmatch("[a-z]+", label)
        assert label not in seen
        seen.add(label)
        assert type(raw) is bytes and raw.isascii() and len(raw) <= 8 * 1024**2
        size += len(raw)
        assert (expected is None) == (i >= 4)
        try:
            parsed = json.loads(raw, object_pairs_hook=unique_names)
        except json.JSONDecodeError as error:
            assert label in {"truncated", "padded"} and expected is None
            assert error.pos >= len(raw) - 12
            continue
        if i < 4:
            assert not defects(parsed) and not defects(expected)
            assert parsed == expected
        elif label == "outside":
            assert defects(parsed) == [("blue", "value", -1000001)]
            parsed["blue"][-1][-1] += 1
            assert parsed == samples[2][2]
        elif label == "excess":
            assert defects(parsed) == [("red", "rows", 16385)]
            assert parsed["red"].pop() == [0, 1, 0, 0]
            assert parsed == samples[3][2]
        else:
            raise AssertionError("expected a syntax failure")
    assert size < 3 * 1024**2
    # Repair the exact final change and require identical bytes elsewhere.
    empty, spaced, bands, full, truncated, padded, outside, excess = (
        raw for _, raw, _ in samples
    )
    assert truncated + b"}" == empty
    assert padded.count(b"-00") == 1 and padded.replace(b"-00", b"-0") == spaced
    assert outside.replace(b"-1000001", b"-1000000") == bands
    assert excess == full[:-2] + b",[0,1,0,0]]}"
    print("Checked eight cases with", size, "input bytes")


if __name__ == "__main__":
    check()
