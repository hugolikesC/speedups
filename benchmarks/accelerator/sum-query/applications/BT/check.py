"""Check the published comprehension and independently reconstruct arrival times."""

import ast
import builtins
import inspect
import keyword
import sys
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, rows):
    if isinstance(node, ast.Subscript):
        rows.add(field(node))
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    x, h, a = arithmetic(node.left, rows)
    y, k, b = arithmetic(node.right, rows)
    return 1 + x + y, 1 + max(h, k), a * b if isinstance(node.op, ast.Mult) else a + b


def check_source():
    text = workload.SOURCE
    assert type(text) is str and len(text) <= 800 and len(text.splitlines()) == 1
    assert text == text.strip()
    published = ast.parse(text).body
    assert len(published) == 1 and isinstance(published[0], ast.Expr)
    query = published[0].value
    function = ast.parse(inspect.getsource(workload.direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(function.body[-1].value)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and len(query.args) == 1 and not query.keywords
    body = query.args[0]
    assert isinstance(body, ast.GeneratorExp) and len(body.generators) == 3
    names, rows, tests = set(), set(), set()
    for clause in body.generators:
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        assert not clause.is_async and len(clause.ifs) == int(bool(rows))
        current = clause.target.id
        for name in (current, clause.iter.id):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and name not in vars(builtins) and name not in names
            names.add(name)
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            pair = {field(test.left), field(test.comparators[0])}
            assert current in pair and len(pair & rows) == 1
            tests.add(type(test.ops[0]))
        rows.add(current)
    assert tests == {ast.GtE, ast.NotEq}
    used = set()
    nodes, depth, terms = arithmetic(body.elt, used)
    assert used == rows and nodes <= 64 and depth <= 16 and terms <= 12
    return names - rows


def independent(data):
    assert prod(map(len, data.values())) <= 4096
    total = 0
    matches = 0
    for owner, packed, cartons, fragile in data["batches"]:
        for worker, fixed, each, extra in data["checkers"]:
            if owner == worker:
                continue
            finish = packed + fixed + each * (cartons - fragile) + (each + extra) * fragile
            for _, end, drive, _ in data["windows"]:
                if packed + drive * 60 > end * 60:
                    continue
                matches += 1
                total += end * 60 - (finish + drive * 60)
    actual = workload.direct(data)
    assert type(actual) is int and actual == total
    return matches


def generated(seed, n, names):
    data = workload.generate(seed, n)
    assert type(data) is dict and set(data) == names
    assert data == workload.generate(seed, n)
    assert len(data["batches"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
    assert all(start < end and (end - drive) * 60 == budget
               for start, end, drive, budget in data["windows"])
    assert all(0 <= fragile <= cartons for _, _, cartons, fragile in data["batches"])
    return data


def main():
    names = check_source()
    for seed in range(10):
        for n in (1, 2, 5, 9, 16, 25):
            data = generated(seed, n, names)
            matches = independent(data)
            if n > 1:
                assert matches > 0
            if n >= 16:
                assert matches > n
                assert sum(w[3] >= max(b[1] for b in data["batches"])
                           for w in data["windows"]) >= 2
    exact = {
        "windows": ((15, 30, 25, 300),),
        "batches": ((7, 300, 3, 2), (8, 301, 1, 0)),
        "checkers": ((7, 5, 2, 1), (8, 15, 5, 10)),
    }
    assert independent(exact) == 1 and workload.direct(exact) == -50
    generated(92, 8192, names)
    print("Passed syntax, 60 tiny cases, exact cutoff and large generation")


if __name__ == "__main__":
    main()
