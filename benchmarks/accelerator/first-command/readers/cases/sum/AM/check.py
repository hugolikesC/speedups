"""Check syntax with the JSON decoder and enforce the separate table rules."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def unique_object(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def problems(data):
    assert type(data) is dict and set(data) == {"red", "blue"}
    errors = []
    for name, rows in data.items():
        assert type(name) is str and type(rows) is list
        if len(rows) > 16384:
            errors.append(("rows", name, len(rows)))
        for index, row in enumerate(rows):
            assert type(row) is list and len(row) == 4
            for column, number in enumerate(row):
                assert type(number) is int
                if abs(number) > 1000000:
                    errors.append(("value", name, index, column, number))
    return errors


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    assert batch == cases()
    names = set()
    total = 0
    for i, case in enumerate(batch):
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in names
        names.add(label)
        assert type(raw) is bytes and 0 < len(raw) <= 8 * 1024**2
        assert raw.isascii() and (expected is None) == (i >= 4)
        total += len(raw)
        try:
            actual = json.loads(raw, object_pairs_hook=unique_object)
        except json.JSONDecodeError as exc:
            assert expected is None
            if label == "leading":
                assert exc.pos == raw.index(b"-00") + 2
                fixed = raw.replace(b"-00", b"-0", 1)
            else:
                assert label == "unfinished" and exc.pos == len(raw) - 1
                fixed = raw[:-1] + b"]}"
            assert not problems(json.loads(fixed, object_pairs_hook=unique_object))
            continue

        if label == "excess":
            assert expected is None
            assert problems(actual) == [("rows", "blue", 16385)]
            assert actual["blue"].pop() == [0, 0, 0, 0]
            assert actual == batch[3][2]
        elif label == "wide":
            assert expected is None
            assert problems(actual) == [("value", "blue", 0, 3, -(1 << 256) - 1)]
        else:
            assert not problems(actual) and not problems(expected)
            assert actual == expected
            if label == "capacity":
                assert all(len(rows) == 16384 for rows in actual.values())
                for j, row in enumerate(actual["red"]):
                    assert row[0] == j and row[0] + row[2] == 1000000
                    assert row == [-v for v in actual["blue"][-1 - j]]
    assert names == {
        "empty", "limits", "escaped", "capacity",
        "excess", "wide", "leading", "unfinished",
    }
    assert total < 3 * 1024**2
    print(len(batch), "documents checked,", total, "bytes")


if __name__ == "__main__":
    main()
