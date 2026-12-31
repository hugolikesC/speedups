"""Check decoding, the table contract and single-error repairs."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_object(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs)
    return obj


def violation(obj):
    if type(obj) is not dict or set(obj) != {"red", "blue"}:
        return "names"
    if any(type(key) is not str for key in obj):
        return "keys"
    for table in obj.values():
        if type(table) is not list or len(table) > 16384:
            return "table"
        for row in table:
            if type(row) is not list or len(row) != 4:
                return "row"
            for cell in row:
                if type(cell) is not int or abs(cell) > 1000000:
                    return "integer"
    return None


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    seen = set()
    total = 0
    originals = {}
    for index, case in enumerate(suite):
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in seen
        seen.add(label)
        assert type(raw) is bytes and 0 < len(raw) <= 8 * 1024 * 1024
        total += len(raw)
        assert (expected is None) == (index >= 4)
        try:
            obj = json.loads(raw.decode("ascii"), object_pairs_hook=unique_object)
        except json.JSONDecodeError:
            assert expected is None
            if label == "unfinished":
                assert raw.replace(b'[}', b'[]}') == originals["empty"]
            else:
                assert label == "padded"
                assert raw.replace(b"-00,", b"-0,") == originals["spaced"]
            continue

        if expected is not None:
            assert violation(obj) is None and violation(expected) is None
            assert obj == expected
            originals[label] = raw
        elif label == "missing":
            assert violation(obj) == "names" and obj == {"red": []}
            assert raw[:-1] + b',"blue":[]}' == originals["empty"]
        else:
            assert label == "overflow" and violation(obj) == "integer"
            assert obj["blue"][-1][-1] == 10**128
            assert raw.replace(b"1" + b"0" * 128, b"983617") == originals["capacity"]

    assert total < 3 * 1024 * 1024
    assert seen == {"empty", "spaced", "mixed", "capacity", "missing", "unfinished", "padded", "overflow"}
    assert len(suite[3][2]["blue"]) == 16384
    assert suite[3][2]["red"] == []


if __name__ == "__main__":
    main()
