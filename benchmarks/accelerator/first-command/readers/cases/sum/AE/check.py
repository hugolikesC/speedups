"""Verify the documents with the standard JSON decoder and explicit limits."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_object(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def violations(value):
    assert type(value) is dict and set(value) == {"red", "blue"}
    problems = []
    for key, rows in value.items():
        assert type(key) is str and type(rows) is list
        if len(rows) > 16384:
            problems.append((key, len(rows)))
        for i, row in enumerate(rows):
            assert type(row) is list and len(row) == 4
            for j, number in enumerate(row):
                assert type(number) is int
                if abs(number) > 1000000:
                    problems.append((key, i, j, number))
    return problems


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    labels = set()
    documents = set()
    repairs = {
        "padding": (b"-00", b"-0"),
        "unfinished": (b"]}", b"]]}"),
    }
    schema_errors = {
        "rollover": [("red", 8191, 3, -(2**1024))],
        "excess": [("blue", 16385)],
    }
    for i, item in enumerate(suite):
        assert type(item) is tuple and len(item) == 3
        name, raw, expected = item
        assert type(name) is str and name.isascii() and name.islower() and name.isalpha()
        assert name not in labels
        labels.add(name)
        assert type(raw) is bytes and raw not in documents
        assert len(raw) <= 8 * 1024**2 and raw.isascii()
        documents.add(raw)
        assert (expected is None) == (i >= 4)
        try:
            decoded = json.loads(raw, object_pairs_hook=unique_object)
        except json.JSONDecodeError:
            assert i >= 4 and name in repairs
            bad, good = repairs[name]
            assert raw.count(bad) == 1
            fixed = json.loads(raw.replace(bad, good), object_pairs_hook=unique_object)
            assert not violations(fixed)
            assert fixed == ({"red": [[0] * 4], "blue": []} if name == "padding"
                             else {"red": [], "blue": [[0] * 4]})
        else:
            if i < 4:
                assert not violations(expected) and not violations(decoded)
                assert expected == decoded
            else:
                assert name in schema_errors and violations(decoded) == schema_errors[name]
    assert set(repairs) | set(schema_errors) == {row[0] for row in suite[4:]}
    assert sum(map(len, documents)) < 3 * 1024**2
    assert suite == cases()


if __name__ == "__main__":
    main()
