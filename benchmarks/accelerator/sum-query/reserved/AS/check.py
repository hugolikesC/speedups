"""Verify source structure, generated records and an itemized installation bill."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def syntax():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    assignment, = (s for s in module.body if isinstance(s, ast.Assign)
                   and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE")
    assert isinstance(assignment.value, ast.Constant) and assignment.value.value == SOURCE
    assert SOURCE.isascii() and 0 < len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    expression = statement.value
    function, = (s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    for binding, name in zip(function.body, ("brackets", "fasteners")):
        assert isinstance(binding, ast.Assign) and binding.targets[0].id == name
        assert binding.value.value.id == "data" and binding.value.slice.value == name
    assert len(function.body) == 3 and isinstance(function.body[-1], ast.Return)
    assert ast.dump(expression) == ast.dump(function.body[-1].value)
    assert expression.func.id == "sum" and not expression.keywords
    query, = expression.args
    assert isinstance(query, ast.GeneratorExp)
    first, second = query.generators
    assert (first.target.id, first.iter.id) == ("bracket", "brackets")
    assert (second.target.id, second.iter.id) == ("screw", "fasteners")
    assert not first.ifs
    condition, = second.ifs
    assert len(condition.ops) == 1 and isinstance(condition.ops[0], ast.NotEq)


def itemized(data):
    # Invoice materials as individual pieces and pool all time before
    # converting the hourly rate. Iterate the catalogue in the opposite order.
    covers = rings = seconds = 0
    for finish, ring, fit_time, setup_time in data["fasteners"]:
        for paint, count, holes, cap in data["brackets"]:
            if finish == paint:
                continue
            seconds += setup_time
            for _ in range(count):
                for _ in range(holes):
                    covers += cap
                    rings += ring
                    seconds += fit_time
    return covers + rings + seconds * 7200 // 3600


def validate(data, n):
    assert type(data) is dict and set(data) == {"brackets", "fasteners"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
            assert 0 <= row[0] <= 6 and all(x > 0 for x in row[1:])


def tiny():
    for seed in (-10**30, -17, -1, 0, 1, 3, 21, 302, 2**95):
        for n in (1, 2, 3, 4, 5, 7, 8, 11, 13, 16):
            data = generate(seed, n)
            validate(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result == itemized(data)
            if n > 1:
                assert result > 0
    # The matching black pair costs zero. The three other pairs cost 198,
    # 198 and 210 cents. A second copy of an offer is still a physical row.
    sample = {"brackets": ((0, 3, 2, 7), (2, 2, 3, 9)),
              "fasteners": ((0, 4, 5, 30), (1, 3, 4, 45))}
    assert direct(sample) == itemized(sample) == 606
    doubled = {key: table * 2 for key, table in sample.items()}
    assert direct(doubled) == itemized(doubled) == 2424
    same = {key: table[:1] for key, table in sample.items()}
    assert direct(same) == itemized(same) == 0


def generation():
    for n in (16, 17, 34, 65, 127, 256):
        data = generate(8273, n)
        validate(data, n)
        assert data == generate(8273, n)
        left = Counter(row[0] for row in data["brackets"])
        right = Counter(row[0] for row in data["fasteners"])
        assert set(left).intersection(right)
        assert max(max(left.values()), max(right.values())) <= (n + 1) // 2
        assert any(i != j and left[i] >= 2 and right[j] >= 2 for i in left for j in right)
    # Only construct the upper endpoint and check its schema.
    validate(generate(-487, 8192), 8192)


if __name__ == "__main__":
    syntax()
    tiny()
    generation()
    print("Checks passed.")
