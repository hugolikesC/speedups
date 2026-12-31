"""Verify the expression, table contract and scheduled distances."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    text = workload.SOURCE
    assert type(text) is str and text.isascii() and len(text) <= 800
    assert text.splitlines() == [text] and all(c.isprintable() for c in text)
    parsed = ast.parse(text)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in direct.body if isinstance(node, ast.Return))
    assert ast.dump(parsed.body[0].value) == ast.dump(result.value)


def check_schema(data, n):
    assert type(data) is dict and set(data) == {"waves", "sectors"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    starts = Counter()
    for code, entries, withdrawals, laps in data["waves"]:
        assert 0 <= withdrawals < entries and 1 <= laps <= 5
        starts[code] += 1
    sections = Counter()
    for code, distance, untimed, order in data["sectors"]:
        assert 0 <= untimed < distance
        sections[code] += 1
        assert sections[code] == order
    assert starts.keys() == sections.keys()
    if n >= 16:
        assert all(3 <= starts[k] <= 9 and 3 <= sections[k] <= 9 for k in starts)


def expected(data):
    # Compute the timed distance of a complete lap, then debit the
    # withdrawn entries separately on every scheduled lap.
    length = Counter()
    excluded = Counter()
    for code, metres, neutral, _ in data["sectors"]:
        length[code] += metres
        excluded[code] += neutral
    booked = cancelled = 0
    for code, entries, withdrawals, laps in data["waves"]:
        lap_distance = length[code] - excluded[code]
        for _ in range(laps):
            booked += entries * lap_distance
            cancelled += withdrawals * lap_distance
    return booked - cancelled


def check():
    check_source()
    example = {
        "waves": ((7, 30, 4, 1), (12, 25, 5, 2), (12, 10, 0, 1)),
        "sectors": ((12, 1000, 120, 1), (7, 600, 0, 1), (12, 850, 30, 2)),
    }
    # Circuit 7 has 26 rider-laps at 600 m and circuit 12 has 50 at 1700 m.
    assert workload.direct(example) == expected(example) == 100600
    for seed in (-27, 0, 1, 2, 37, 50, 9999, 10**15):
        for n in (1, 2, 3, 5, 8, 9, 14, 15, 16, 17, 25, 32):
            data = workload.generate(seed, n)
            check_schema(data, n)
            assert data == workload.generate(seed, n)
            answer = workload.direct(data)
            assert type(answer) is int and answer == expected(data)
    assert workload.generate(1, 16) != workload.generate(2, 16)
    for n in (128, 513, 8192):
        check_schema(workload.generate(73, n), n)


if __name__ == "__main__":
    check()
