"""Validate syntax, decoded keys, exact schema and manifest contents."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def unique_dict(pairs):
    data = dict(pairs)
    assert len(data) == len(pairs)
    return data


def violation(data):
    if type(data) is not dict or set(data) != {"red", "blue"}:
        return "keys"
    for table in data.values():
        if type(table) is not list or len(table) > 16384:
            return "rows"
        for row in table:
            if type(row) is not list or len(row) != 4:
                return "shape"
            for number in row:
                if type(number) is not int or abs(number) > 1000000:
                    return "integer"
    return None


def main():
    suite = cases()
    assert len(suite) == 8 and suite == cases()
    assert sum(len(raw) for _, raw, _ in suite) < 3 * 1024**2
    assert len({raw for _, raw, _ in suite}) == 8
    seen = set()
    problems = (None,) * 4 + ("syntax", "syntax", "integer", "rows")
    for case, problem in zip(suite, problems):
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and re.fullmatch("[a-z]+", label)
        assert label not in seen
        seen.add(label)
        assert type(raw) is bytes and 0 < len(raw) <= 8 * 1024**2
        assert (expected is None) == (problem is not None)
        try:
            data = json.loads(raw.decode("ascii"), object_pairs_hook=unique_dict)
        except json.JSONDecodeError:
            assert problem == "syntax"
            continue
        assert violation(data) == problem
        if problem is None:
            assert violation(expected) is None and data == expected
        elif problem == "integer":
            assert data["red"][0][-1] == 101 * 9901 == 1000001
            data["red"][0][-1] -= 1
            assert violation(data) is None
        elif problem == "rows":
            assert len(data["red"]) == 16385
            data["red"].pop()
            assert violation(data) is None and data["red"] == suite[3][2]["red"]

    assert suite[4][1] + b"]\n}" == suite[2][1]
    fixed = json.loads(suite[5][1].replace(b"0042", b"42"))
    assert violation(fixed) is None
    inbound = suite[2][2]["red"]
    assert [a + b for a, b in zip(inbound[-3][2:], inbound[-2][2:])] == [0, 0]
    dock = suite[3][2]
    assert len(dock["red"]) == len(dock["blue"]) == 16384
    for (t, sku, qty, mass), departure in zip(dock["red"], dock["blue"]):
        assert qty > 0 and mass % qty == 0
        assert departure == [t + 45, sku, -qty, -mass]
    print("All eight cases passed.")


if __name__ == "__main__":
    main()
