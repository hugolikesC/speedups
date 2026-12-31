"""Validate the inventory formula against an item-by-item work list."""

import ast
import inspect
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def check_formula():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    function, = ast.parse(inspect.getsource(direct)).body
    assert isinstance(statement, ast.Expr) and isinstance(function.body[-1], ast.Return)
    assert ast.dump(statement.value) == ast.dump(function.body[-1].value)
    outer, inner = statement.value.args[0].generators
    assert (outer.iter.id, inner.iter.id) == ("cabinets", "visits")
    assert not outer.ifs
    comparison, = inner.ifs
    assert len(comparison.ops) == 1 and isinstance(comparison.ops[0], ast.Eq)


def check_shape(data, n):
    assert type(data) is dict and set(data) == {"cabinets", "visits"}
    sample = range(n) if n <= 32 else (0, n // 4, n // 2, n - 1)
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for i in sample:
            row = rows[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(value) is int and 0 <= value <= 1000000 for value in row)
    for i in sample:
        drawers, _, assigned, loaned = data["cabinets"][i]
        assert drawers > 0 and 0 <= loaned <= assigned
        assert min(data["visits"][i][1:]) > 0


def itemised(data):
    seconds = 0
    for zone, handling, label, record in data["visits"]:
        for drawers, room, total, away in data["cabinets"]:
            if zone != room:
                continue
            for _ in range(drawers):
                seconds += handling
            for item in range(total):
                seconds += record if item < away else label
    return seconds


def main():
    check_formula()
    example = {
        "cabinets": ((2, 0, 4, 1), (3, 0, 6, 0), (2, 1, 4, 0)),
        "visits": ((0, 6, 5, 30), (1, 8, 10, 45), (0, 7, 20, 40)),
    }
    assert direct(example) == itemised(example) == 105 + 56 + 255
    for seed in (-19, 0, 1, 84, 171, 35891):
        for n in (1, 2, 3, 4, 5, 8, 9, 12, 16, 23):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_shape(data, n)
            result = direct(data)
            assert type(result) is int and result == itemised(data) > 0
            cabinets = Counter(row[1] for row in data["cabinets"])
            visits = Counter(row[0] for row in data["visits"])
            assert cabinets.keys() == visits.keys()
            if n >= 16:
                assert min(visits.values()) == 1
                assert any(visits[k] > 1 and cabinets[k] > 1 for k in visits)
    for n in (257, 8192):
        check_shape(generate(73, n), n)
    print("Checked formula, manual example, 60 small inputs and two larger generations.")


if __name__ == "__main__":
    main()
