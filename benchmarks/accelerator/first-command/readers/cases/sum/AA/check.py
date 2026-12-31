"""Check JSON syntax separately from the bounded table schema."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_fields(items):
    result = dict(items)
    assert len(items) == len(result)
    return result


def conforms(value):
    if type(value) is not dict or set(value) != {"red", "blue"}:
        return False
    for name, table in value.items():
        if type(name) is not str or type(table) is not list or len(table) > 16384:
            return False
        for row in table:
            if type(row) is not list or len(row) != 4:
                return False
            if any(type(x) is not int or abs(x) > 1000000 for x in row):
                return False
    return True


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8 and examples == cases()
    assert sum(len(raw) for _, raw, _ in examples) < 3 * 1024**2
    by_label = {}
    errors = set()
    for i, item in enumerate(examples):
        assert type(item) is tuple and len(item) == 3
        label, raw, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in by_label
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) <= 8 * 1024**2
        by_label[label] = raw
        if i < 4:
            assert conforms(expected)
        else:
            assert expected is None
        try:
            parsed = json.loads(raw, object_pairs_hook=unique_fields)
        except json.JSONDecodeError:
            assert expected is None
            errors.add(label)
            continue
        if expected is None:
            assert label == "underflow" and not conforms(parsed)
            assert parsed == {"blue": [[1, 2, 3, -1000001]], "red": []}
        else:
            assert conforms(parsed) and parsed == expected

    assert errors == {"vertical", "leading", "unclosed"}
    assert len(json.loads(by_label["packed"])["red"]) == 16384
    striped = by_label["striped"]
    assert striped[4095:4101] == br"\u0062"
    assert striped[8191:8199] == b"-1000000"
    assert by_label["vertical"] == striped[:-1] + b"\v"
    # Repair one fault per invalid document and check the resulting schema.
    repaired = (
        by_label["vertical"][:-1],
        by_label["leading"].replace(b"-01", b"-1"),
        by_label["unclosed"][:-1] + b"]}",
        by_label["underflow"].replace(b"-1000001", b"-1000000"),
    )
    for raw in repaired:
        assert conforms(json.loads(raw, object_pairs_hook=unique_fields))
    print("Verified all eight documents and four repairs.")


if __name__ == "__main__":
    main()
