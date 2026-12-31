"""Check the expression, timing sheets and sign of each aggregate."""

import ast
from collections import Counter
import inspect
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_expression():
    text = workload.SOURCE
    assert type(text) is str and text.isascii() and len(text) <= 800
    assert text.splitlines() == [text]
    (statement,) = ast.parse(text).body
    (function,) = ast.parse(inspect.getsource(workload.direct)).body
    assert isinstance(statement, ast.Expr)
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(statement.value) == ast.dump(function.body[-1].value)


def sheets(seed, n):
    data = workload.generate(seed, n)
    assert type(data) is dict and set(data) == {"openers", "finishers"}
    assert all(type(name) is str for name in data)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    assert data == workload.generate(seed, n)
    return data


def weighted_change(data):
    # Each half's improvement contributes once per eligible opposite half.
    starts = Counter(row[0] for row in data["openers"])
    ends = Counter(row[2] for row in data["finishers"])
    assert starts.keys() & ends.keys()
    if len(data["openers"]) >= 16:
        assert any(starts[p] >= 2 and ends[p] >= 2 for p in starts)
        assert len(starts) > 1 and len(ends) > 1
    total = 0
    for pool, previous, first, second in data["openers"]:
        total += (previous - first - second) * ends[pool]
    for third, fourth, pool, previous in data["finishers"]:
        total += (previous - third - fourth) * starts[pool]
    return total


def check_examples():
    # Pool 7 has two identical opening trials saving 10 each. Its two
    # closing trials lose 4 and 20 respectively. The other pools miss.
    data = {
        "openers": (
            (7, 11210, 5700, 5500),
            (7, 11210, 5700, 5500),
            (8, 11000, 6100, 6200),
        ),
        "finishers": (
            (5600, 5504, 7, 11100),
            (5700, 5520, 7, 11200),
            (5800, 5900, 9, 11300),
        ),
    }
    assert weighted_change(data) == workload.direct(data) == -8
    single = {"openers": data["openers"][:1], "finishers": data["finishers"][:1]}
    assert workload.direct(single) == 6
    single["finishers"] = data["finishers"][-1:]
    assert workload.direct(single) == 0
    # A matching pair can also give zero through exact cancellation.
    single["finishers"] = ((5600, 5510, 7, 11100),)
    assert weighted_change(single) == workload.direct(single) == 0


if __name__ == "__main__":
    check_expression()
    check_examples()
    for seed in (-901, -1, 0, 1, 2, 13, 191, 1729, 2**64 + 55):
        for n in (*range(1, 18), 31, 32, 33):
            data = sheets(seed, n)
            expected = weighted_change(data)
            answer = workload.direct(data)
            assert type(answer) is int and answer == expected, (seed, n)
    sheets(73, 8192)
