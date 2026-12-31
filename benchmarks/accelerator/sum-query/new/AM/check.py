"""Validate the query and recompute the balance score from physical distances."""

import ast
import builtins
from itertools import product
from keyword import iskeyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def reference(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value < 4
    return node.value.id


def limits(node, variables):
    if isinstance(node, ast.Subscript):
        variables.add(reference(node))
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, d, x = limits(node.left, variables)
    b, e, y = limits(node.right, variables)
    return 1 + a + b, 1 + max(d, e), x * y if isinstance(node.op, ast.Mult) else x + y


def syntax():
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    literal, = (node.value for node in module.body if isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "SOURCE")
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returned, = (s.value for s in function.body if isinstance(s, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(returned)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    bound, tables = set(), set()
    for i, clause in enumerate(gen.generators):
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        name, table = clause.target.id, clause.iter.id
        for symbol in (name, table):
            assert symbol.isascii() and symbol.isidentifier() and not symbol.startswith("_")
            assert not iskeyword(symbol) and not hasattr(builtins, symbol)
        assert not clause.is_async and len(clause.ifs) == int(i > 0)
        if i:
            comparison, = clause.ifs
            assert isinstance(comparison, ast.Compare) and len(comparison.ops) == 1
            assert isinstance(comparison.ops[0], ast.LtE if i == 1 else ast.GtE)
            pair = {reference(comparison.left), reference(comparison.comparators[0])}
            assert name in pair and len(pair & bound) == 1
        bound.add(name)
        tables.add(table)
    assert tables == {"carriages", "frontloads", "rearloads"} and len(bound | tables) == 6
    variables = set()
    nodes, height, terms = limits(gen.elt, variables)
    assert variables == bound and nodes <= 64 and height <= 16 and terms == 9


def schema(data, n):
    assert type(data) is dict and set(data) == {"carriages", "frontloads", "rearloads"}
    assert len(data["frontloads"]) == n
    for table, rows in data.items():
        assert type(rows) is tuple and 1 <= len(rows) <= n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            assert row[0] > 0 and row[1] > 0 and row[3] > 0
            if table != "carriages":
                assert row[2] == row[0] * row[1]


def replay(data):
    assert max(map(len, data.values())) <= 32
    total = count = 0
    for tail, nose, car in product(data["rearloads"], data["frontloads"], data["carriages"]):
        if tail[0] > car[1] or nose[0] > car[0]:
            continue
        count += 1
        # Work from mass and arm length, assigning the empty bias to its end.
        front = nose[0] * nose[1] + max(car[2], 0)
        rear = tail[0] * tail[1] + max(-car[2], 0)
        gap = abs(front - rear)
        for _ in range(car[3]):
            total += gap**2 * (nose[3] * tail[3])
    assert count > 0
    return total


def check_tiny(data):
    expected = replay(data)
    actual = direct(data)
    assert type(actual) is int and actual == expected
    reflected = {
        "carriages": tuple((b, a, -bias, units) for a, b, bias, units in data["carriages"]),
        "frontloads": data["rearloads"],
        "rearloads": data["frontloads"],
    }
    assert direct(reflected) == expected
    if len(data["frontloads"]) >= 16:
        for car in data["carriages"]:
            assert sum(r[0] <= car[0] for r in data["frontloads"]) >= 2
            assert sum(r[0] <= car[1] for r in data["rearloads"]) >= 2


def main():
    syntax()
    for seed in (0, 1, 2, 93, -11, 2**53 + 1):
        for n in (1, 2, 3, 5, 8, 11, 16, 21, 29):
            data = generate(seed, n)
            assert data == generate(seed, n)
            schema(data, n)
            check_tiny(data)

    # Two exact limits, two overweight lots and one perfectly balanced pair.
    fixture = {
        "carriages": ((500, 600, 0, 2), (500, 600, 5000, 1)),
        "frontloads": ((500, 360, 180000, 3), (550, 300, 165000, 5)),
        "rearloads": ((600, 300, 180000, 7), (600, 310, 186000, 1), (650, 300, 195000, 4)),
    }
    check_tiny(fixture)
    assert direct(fixture) == 744_000_000
    schema(generate(271, 8192), 8192)
    print("Syntax, 54 tiny cases and their reflections, boundary fixture and generation passed.")


if __name__ == "__main__":
    main()
